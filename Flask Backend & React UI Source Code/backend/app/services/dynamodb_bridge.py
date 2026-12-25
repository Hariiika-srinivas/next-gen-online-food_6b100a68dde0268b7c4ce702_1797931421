"""Flask DynamoDB Bridge — single source of truth for DynamoDB persistence.

Production strictly requires DATA_BACKEND=dynamodb (via EC2 IAM role FoodDeliveryEC2Role).
Local mock mode (DynamoDBLocalMockStore) is allowed ONLY in explicit testing or non-production
local development and is never used as a fallback when DynamoDB is unavailable.
SQLite is rejected across the Flask backend.
"""

from __future__ import annotations

import os
from pathlib import Path
import sys
from typing import Any

from flask import current_app, has_app_context

_REPO_ROOT = Path(__file__).resolve().parents[4]
_DDB_DIR = _REPO_ROOT / "DynamoDB Database Schema Scripts"
if _DDB_DIR.is_dir() and str(_DDB_DIR) not in sys.path:
    sys.path.insert(0, str(_DDB_DIR))

from dynamodb_adapter import (  # noqa: E402
    Boto3DynamoDBStore,
    DuplicateRecordError,
    DynamoDBError,
    DynamoDBLocalMockStore,
    DynamoDBTableMissingError,
    FoodDeliveryStore,
    REQUIRED_LOGICAL_TABLES,
    ValidationError as DynamoDBValidationError,
    create_store,
    normalize_endpoint_url,
)

__all__ = [
    "DuplicateRecordError",
    "DynamoDBError",
    "DynamoDBTableMissingError",
    "DynamoDBValidationError",
    "FoodDeliveryStore",
    "REQUIRED_LOGICAL_TABLES",
    "get_active_data_backend",
    "get_nosql_store",
    "init_store",
    "reset_store",
    "validate_dynamodb_startup",
]

_FALLBACK_STORE: FoodDeliveryStore | None = None


def get_active_data_backend() -> str:
    if has_app_context():
        raw = str(current_app.config.get("DATA_BACKEND") or "").strip().lower()
        if raw:
            return raw
    return (os.getenv("DATA_BACKEND") or "dynamodb").strip().lower()


def _build_store_from_config(config: dict[str, Any]) -> FoodDeliveryStore:
    backend = str(config.get("DATA_BACKEND") or "dynamodb").strip().lower()
    env_name = str(config.get("ENV_NAME") or "development").strip().lower()

    if backend == "sqlite":
        raise DynamoDBError(
            "SQLite backend is disabled. Configure DATA_BACKEND=dynamodb (or 'mock' for isolated local tests only)."
        )
    if env_name == "production" and backend != "dynamodb":
        raise DynamoDBError(
            f"Production requires DATA_BACKEND=dynamodb (got {backend!r}). "
            "SQLite and in-memory mock fallbacks are forbidden in production."
        )
    if backend not in {"dynamodb", "mock"}:
        raise DynamoDBError(
            f"Unsupported DATA_BACKEND={backend!r}. Expected 'dynamodb' (production) or 'mock' (testing/local dev only)."
        )

    if backend == "mock":
        return DynamoDBLocalMockStore()

    region = str(config.get("AWS_REGION") or "ap-south-1").strip()
    prefix = str(config.get("DYNAMODB_TABLE_PREFIX") or "nextgen_food_").strip()
    endpoint = normalize_endpoint_url(config.get("DYNAMODB_ENDPOINT_URL"))
    return create_store(
        "dynamodb",
        region_name=region,
        table_prefix=prefix,
        endpoint_url=endpoint,
    )


def init_store(app, *, store_override: FoodDeliveryStore | None = None) -> FoodDeliveryStore:
    """Bind the configured DynamoDB (or explicit test mock) store onto app.extensions."""
    if store_override is not None:
        env_name = str(app.config.get("ENV_NAME") or "development").strip().lower()
        if env_name == "production" and isinstance(store_override, DynamoDBLocalMockStore):
            raise DynamoDBError("In-memory mock store cannot be attached in production.")
        store = store_override
    else:
        store = _build_store_from_config(app.config)
    app.extensions["dynamodb_store"] = store
    return store


def get_nosql_store() -> FoodDeliveryStore:
    """Return the active FoodDeliveryStore bound to the Flask app context."""
    global _FALLBACK_STORE
    if has_app_context():
        existing = current_app.extensions.get("dynamodb_store")
        if existing is not None:
            return existing
        store = _build_store_from_config(current_app.config)
        current_app.extensions["dynamodb_store"] = store
        return store

    if _FALLBACK_STORE is None:
        raw_backend = (os.getenv("DATA_BACKEND") or "dynamodb").strip().lower()
        if raw_backend == "sqlite":
            raise DynamoDBError("SQLite backend is disabled. Set DATA_BACKEND=dynamodb.")
        _FALLBACK_STORE = create_store(
            raw_backend,
            region_name=os.getenv("AWS_REGION") or "ap-south-1",
            table_prefix=os.getenv("DYNAMODB_TABLE_PREFIX") or "nextgen_food_",
            endpoint_url=normalize_endpoint_url(os.getenv("DYNAMODB_ENDPOINT_URL")),
        )
    return _FALLBACK_STORE


def reset_store(app=None) -> None:
    """Clear cached store (used by unit tests)."""
    global _FALLBACK_STORE
    _FALLBACK_STORE = None
    if app is not None:
        app.extensions.pop("dynamodb_store", None)
    elif has_app_context():
        current_app.extensions.pop("dynamodb_store", None)


def validate_dynamodb_startup(app) -> dict[str, Any]:
    """Validate DynamoDB credentials/access and confirm all 7 required tables exist.

    NEVER creates or deletes tables automatically.
    """
    store = app.extensions.get("dynamodb_store") or init_store(app)
    backend = str(app.config.get("DATA_BACKEND") or "dynamodb").strip().lower()
    env_name = str(app.config.get("ENV_NAME") or "development").strip().lower()

    if backend == "dynamodb":
        if not isinstance(store, Boto3DynamoDBStore) and not hasattr(store, "verify_tables"):
            raise DynamoDBError("Expected live Boto3DynamoDBStore for DATA_BACKEND=dynamodb.")
        result = store.verify_tables()
        if env_name == "production" and not result.get("dynamodbConnected"):
            raise DynamoDBError(
                "Production startup aborted: DynamoDB connectivity could not be verified."
            )
        app.logger.info(
            "DynamoDB startup verification passed: region=%s prefix=%s tables=%d",
            result.get("region"),
            result.get("tablePrefix"),
            len(result.get("tablesVerified", [])),
        )
        return result

    return store.verify_tables()
