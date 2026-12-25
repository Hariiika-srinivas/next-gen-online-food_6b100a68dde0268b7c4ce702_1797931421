from __future__ import annotations

import os
import re
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _parse_origins(raw: str) -> list[str]:
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


def _parse_bool(raw: str | None, default: bool = False) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"true", "1", "yes"}


def _env_non_empty(name: str) -> str | None:
    val = os.getenv(name)
    if val is None:
        return None
    stripped = val.strip()
    return stripped or None


def _normalize_endpoint_url(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = raw.strip()
    if not cleaned or cleaned.lower() in {"none", "null"}:
        return None
    return cleaned


class BaseConfig:
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_NAME = "Authorization"
    JWT_HEADER_TYPE = "Bearer"
    JSON_SORT_KEYS = False
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
    SEED_DEMO_DATA = False
    DEMO_USER_PASSWORD = "DemoPass@2026"
    ENV_NAME = "base"
    DATA_BACKEND = "dynamodb"
    NOTIFICATION_BACKEND = "mock"
    AWS_REGION = "ap-south-1"
    DYNAMODB_TABLE_PREFIX = "nextgen_food_"
    DYNAMODB_ENDPOINT_URL = None
    SNS_ORDER_TOPIC_ARN = ""
    SKIP_DYNAMODB_STARTUP_CHECK = False


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    ENV_NAME = "development"


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    ENV_NAME = "testing"
    SEED_DEMO_DATA = False
    SECRET_KEY = "test-secret-key-not-for-production"
    JWT_SECRET_KEY = "test-jwt-secret-key-not-for-production"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    CORS_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
    # Isolated in-memory DynamoDB mock adapter (never claims live AWS connectivity)
    DATA_BACKEND = "mock"
    NOTIFICATION_BACKEND = "mock"
    AWS_REGION = "ap-south-1"
    DYNAMODB_TABLE_PREFIX = "nextgen_food_"
    DYNAMODB_ENDPOINT_URL = None
    SNS_ORDER_TOPIC_ARN = ""
    SKIP_DYNAMODB_STARTUP_CHECK = True


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False
    ENV_NAME = "production"
    DATA_BACKEND = "dynamodb"
    SEED_DEMO_DATA = False  # Never auto-seed production
    SKIP_DYNAMODB_STARTUP_CHECK = False


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


_MIN_PROD_SECRET_LEN = 32
_SNS_TOPIC_ARN_RE = re.compile(r"^arn:aws:sns:[a-z0-9-]+:\d{12}:[A-Za-z0-9._-]+$")


def is_valid_sns_topic_arn(topic_arn: str | None) -> bool:
    return bool(topic_arn and _SNS_TOPIC_ARN_RE.match(topic_arn.strip()))


def apply_runtime_env(app) -> bool:
    """Resolve runtime environment variables at create_app() time.

    Enforces DynamoDB-only persistence and live SNS notifications in production
    (never falls back to SQLite, mock storage, or weak/ephemeral secrets).
    Returns True if JWT_SECRET_KEY fell back to an ephemeral generated key (non-production only).
    """
    is_testing = bool(app.config.get("TESTING"))
    env_name = str(app.config.get("ENV_NAME", "development")).strip().lower()

    secret_key = _env_non_empty("SECRET_KEY") or (
        str(app.config.get("SECRET_KEY") or "").strip() or None
    )
    jwt_secret = _env_non_empty("JWT_SECRET_KEY") or (
        str(app.config.get("JWT_SECRET_KEY") or "").strip() or None
    )
    used_ephemeral_jwt = False

    if not is_testing:
        if env_name == "production":
            if not secret_key or len(secret_key) < _MIN_PROD_SECRET_LEN:
                raise RuntimeError(
                    f"Production requires SECRET_KEY of at least {_MIN_PROD_SECRET_LEN} characters "
                    "supplied via environment variable."
                )
            if not jwt_secret or len(jwt_secret) < _MIN_PROD_SECRET_LEN:
                raise RuntimeError(
                    f"Production requires JWT_SECRET_KEY of at least {_MIN_PROD_SECRET_LEN} characters "
                    "supplied via environment variable."
                )
            app.config["SECRET_KEY"] = secret_key
            app.config["JWT_SECRET_KEY"] = jwt_secret
        else:
            app.config["SECRET_KEY"] = secret_key or os.urandom(32).hex()
            if jwt_secret:
                app.config["JWT_SECRET_KEY"] = jwt_secret
            else:
                app.config["JWT_SECRET_KEY"] = os.urandom(32).hex()
                used_ephemeral_jwt = True

        app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(
            hours=int(_env_non_empty("JWT_EXPIRES_HOURS") or "12")
        )
        app.config["CORS_ORIGINS"] = _parse_origins(
            _env_non_empty("CORS_ORIGINS")
            or "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
        )

    if env_name == "production":
        app.config["SEED_DEMO_DATA"] = False
    elif not is_testing:
        app.config["SEED_DEMO_DATA"] = _parse_bool(os.getenv("SEED_DEMO_DATA"), default=False)

    app.config["DEMO_USER_PASSWORD"] = _env_non_empty("DEMO_USER_PASSWORD") or "DemoPass@2026"

    if not is_testing:
        configured_backend = (_env_non_empty("DATA_BACKEND") or "dynamodb").lower()
        if configured_backend == "sqlite":
            raise RuntimeError(
                "DATA_BACKEND=sqlite is no longer supported. "
                "Configure DATA_BACKEND=dynamodb (or 'mock' for isolated local dev/testing only)."
            )
        if env_name == "production" and configured_backend != "dynamodb":
            raise RuntimeError(
                f"Production requires DATA_BACKEND=dynamodb (received {configured_backend!r}). "
                "SQLite and in-memory mock fallbacks are strictly disabled in production."
            )
        if configured_backend not in {"dynamodb", "mock"}:
            raise RuntimeError(
                f"Unsupported DATA_BACKEND={configured_backend!r}. "
                "Expected 'dynamodb' (production) or 'mock' (testing/local dev only)."
            )

        configured_notif = (
            _env_non_empty("NOTIFICATION_BACKEND")
            or ("sns" if env_name == "production" else "mock")
        ).lower()
        aws_region = _env_non_empty("AWS_REGION") or "ap-south-1"
        table_prefix = _env_non_empty("DYNAMODB_TABLE_PREFIX") or "nextgen_food_"
        endpoint_url = _normalize_endpoint_url(_env_non_empty("DYNAMODB_ENDPOINT_URL"))
        sns_topic_arn = _env_non_empty("SNS_ORDER_TOPIC_ARN") or ""

        if endpoint_url is not None and not endpoint_url.startswith(("https://", "http://")):
            raise RuntimeError(
                f"Invalid DYNAMODB_ENDPOINT_URL={endpoint_url!r}. "
                "Leave empty (or NONE) for AWS DynamoDB, or provide a valid http(s) URL."
            )

        if configured_notif not in {"sns", "mock"}:
            raise RuntimeError(
                f"Unsupported NOTIFICATION_BACKEND={configured_notif!r}. "
                "Expected 'sns' (production) or 'mock' (testing/local dev only)."
            )
        if env_name == "production":
            if configured_notif != "sns":
                raise RuntimeError(
                    f"Production requires NOTIFICATION_BACKEND=sns (received {configured_notif!r}). "
                    "Mock notification fallback is strictly disabled in production."
                )
            if not is_valid_sns_topic_arn(sns_topic_arn):
                raise RuntimeError(
                    "Production requires a valid SNS_ORDER_TOPIC_ARN "
                    "(arn:aws:sns:<region>:<account-id>:<topic-name>)."
                )
        elif configured_notif == "sns" and not is_valid_sns_topic_arn(sns_topic_arn):
            raise RuntimeError(
                "NOTIFICATION_BACKEND=sns requires a valid SNS_ORDER_TOPIC_ARN "
                "(arn:aws:sns:<region>:<account-id>:<topic-name>)."
            )

        app.config["DATA_BACKEND"] = configured_backend
        app.config["NOTIFICATION_BACKEND"] = configured_notif
        app.config["AWS_REGION"] = aws_region
        app.config["DYNAMODB_TABLE_PREFIX"] = table_prefix
        app.config["DYNAMODB_ENDPOINT_URL"] = endpoint_url
        app.config["SNS_ORDER_TOPIC_ARN"] = sns_topic_arn
        app.config["SKIP_DYNAMODB_STARTUP_CHECK"] = (
            False
            if env_name == "production"
            else _parse_bool(os.getenv("SKIP_DYNAMODB_STARTUP_CHECK"), default=False)
        )
    return used_ephemeral_jwt
