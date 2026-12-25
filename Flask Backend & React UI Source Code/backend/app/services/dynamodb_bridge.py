"""Flask DynamoDB Bridge — connects backend to Milestone 2 DynamoDB abstraction."""

from __future__ import annotations

import os
from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[4]
_DDB_DIR = _REPO_ROOT / "DynamoDB Database Schema Scripts"
if _DDB_DIR.is_dir() and str(_DDB_DIR) not in sys.path:
    sys.path.insert(0, str(_DDB_DIR))

from dynamodb_adapter import FoodDeliveryStore, create_store  # noqa: E402


def get_active_data_backend() -> str:
    raw = (os.getenv("DATA_BACKEND") or "sqlite").strip().lower()
    if raw in {"dynamodb", "mock", "sqlite"}:
        return raw
    return "sqlite"


def get_nosql_store() -> FoodDeliveryStore:
    """Return configured DynamoDB adapter (live Boto3 or zero-cost local mock)."""
    mode = get_active_data_backend()
    return create_store("dynamodb" if mode == "dynamodb" else "mock")
