import os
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


class BaseConfig:
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_NAME = "Authorization"
    JWT_HEADER_TYPE = "Bearer"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
    SEED_DEMO_DATA = False
    DEMO_USER_PASSWORD = "DemoPass@2026"
    ENV_NAME = "base"


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    ENV_NAME = "development"


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    ENV_NAME = "testing"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SEED_DEMO_DATA = False
    SECRET_KEY = "test-secret-key-not-for-production"
    JWT_SECRET_KEY = "test-jwt-secret-key-not-for-production"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    CORS_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
    DATA_BACKEND = "sqlite"
    NOTIFICATION_BACKEND = "mock"
    AWS_REGION = "ap-south-1"
    DYNAMODB_TABLE_PREFIX = "nextgen_food_"
    DYNAMODB_ENDPOINT_URL = None
    SNS_ORDER_TOPIC_ARN = ""


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False
    ENV_NAME = "production"
    SEED_DEMO_DATA = False  # Never auto-seed production


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def apply_runtime_env(app) -> bool:
    """Resolve runtime environment variables at create_app() time.

    Returns True if JWT_SECRET_KEY fell back to an ephemeral generated key.
    """
    is_testing = bool(app.config.get("TESTING"))
    env_name = app.config.get("ENV_NAME", "development")

    secret_key = _env_non_empty("SECRET_KEY")
    jwt_secret = _env_non_empty("JWT_SECRET_KEY")
    used_ephemeral_jwt = False

    if not is_testing:
        app.config["SECRET_KEY"] = secret_key or os.urandom(32).hex()
        if jwt_secret:
            app.config["JWT_SECRET_KEY"] = jwt_secret
        else:
            app.config["JWT_SECRET_KEY"] = os.urandom(32).hex()
            used_ephemeral_jwt = True

        app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(
            hours=int(_env_non_empty("JWT_EXPIRES_HOURS") or "12")
        )
        app.config["SQLALCHEMY_DATABASE_URI"] = _env_non_empty(
            "DATABASE_URL"
        ) or f"sqlite:///{(BASE_DIR / 'instance' / 'nextgen_food.db').as_posix()}"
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
        app.config["DATA_BACKEND"] = (_env_non_empty("DATA_BACKEND") or "sqlite").lower()
        app.config["NOTIFICATION_BACKEND"] = (_env_non_empty("NOTIFICATION_BACKEND") or "mock").lower()
        app.config["AWS_REGION"] = _env_non_empty("AWS_REGION") or "ap-south-1"
        app.config["DYNAMODB_TABLE_PREFIX"] = _env_non_empty("DYNAMODB_TABLE_PREFIX") or "nextgen_food_"
        raw_ddb_endpoint = _env_non_empty("DYNAMODB_ENDPOINT_URL")
        app.config["DYNAMODB_ENDPOINT_URL"] = (
            None
            if not raw_ddb_endpoint or raw_ddb_endpoint.lower() in {"none", "null"}
            else raw_ddb_endpoint
        )
        app.config["SNS_ORDER_TOPIC_ARN"] = _env_non_empty("SNS_ORDER_TOPIC_ARN") or ""
    return used_ephemeral_jwt
