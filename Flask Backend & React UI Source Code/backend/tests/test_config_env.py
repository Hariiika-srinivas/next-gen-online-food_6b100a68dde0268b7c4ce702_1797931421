from __future__ import annotations

import pytest

from app import create_app
from app.repositories import UserRepository
from app.services.dynamodb_bridge import DynamoDBTableMissingError


class _FakeDynamoClient:
    def __init__(self, missing: set[str] | None = None):
        self.missing = missing or set()
        self.described: list[str] = []
        self.created: list[str] = []
        self.deleted: list[str] = []

    def describe_table(self, TableName):
        self.described.append(TableName)
        if TableName in self.missing:
            err = RuntimeError("Table not found")
            err.response = {"Error": {"Code": "ResourceNotFoundException"}}
            raise err
        return {"Table": {"TableName": TableName, "TableStatus": "ACTIVE"}}

    def create_table(self, **kwargs):
        self.created.append(kwargs.get("TableName", ""))
        raise AssertionError("Startup must never auto-create tables")

    def delete_table(self, **kwargs):
        self.deleted.append(kwargs.get("TableName", ""))
        raise AssertionError("Startup must never auto-delete tables")


def _build_fake_ddb_store(client):
    import sys
    from pathlib import Path

    ddb_dir = Path(__file__).resolve().parents[3] / "DynamoDB Database Schema Scripts"
    if str(ddb_dir) not in sys.path:
        sys.path.insert(0, str(ddb_dir))
    from dynamodb_adapter import Boto3DynamoDBStore

    class _FakeTable:
        def __init__(self, name):
            self.name = name

    class _FakeResource:
        def Table(self, name):
            return _FakeTable(name)

    return Boto3DynamoDBStore(
        region_name="ap-south-1",
        table_prefix="nextgen_food_",
        resource=_FakeResource(),
        client=client,
    )


_STRONG_SECRET = "s" * 40
_STRONG_JWT = "j" * 40
_VALID_SNS_ARN = "arn:aws:sns:ap-south-1:469785781793:nextgen-food-order-events"


def _set_valid_prod_env(monkeypatch):
    monkeypatch.setenv("DATA_BACKEND", "dynamodb")
    monkeypatch.setenv("NOTIFICATION_BACKEND", "sns")
    monkeypatch.setenv("AWS_REGION", "ap-south-1")
    monkeypatch.setenv("DYNAMODB_TABLE_PREFIX", "nextgen_food_")
    monkeypatch.setenv("DYNAMODB_ENDPOINT_URL", "")
    monkeypatch.setenv("SNS_ORDER_TOPIC_ARN", _VALID_SNS_ARN)
    monkeypatch.setenv("SECRET_KEY", _STRONG_SECRET)
    monkeypatch.setenv("JWT_SECRET_KEY", _STRONG_JWT)


def test_runtime_env_variables_loaded_with_mock_dev_store(monkeypatch):
    monkeypatch.setenv("DATA_BACKEND", "mock")
    monkeypatch.setenv("NOTIFICATION_BACKEND", "mock")
    monkeypatch.setenv("JWT_SECRET_KEY", "unit-test-custom-jwt-secret-value")
    monkeypatch.setenv("SEED_DEMO_DATA", "true")
    monkeypatch.setenv("DEMO_USER_PASSWORD", "CustomSeedPass#99")

    app = create_app("development")
    assert app.config["DATA_BACKEND"] == "mock"
    assert app.config["NOTIFICATION_BACKEND"] == "mock"
    assert app.config["JWT_SECRET_KEY"] == "unit-test-custom-jwt-secret-value"
    assert app.config["SEED_DEMO_DATA"] is True
    assert app.config["DEMO_USER_PASSWORD"] == "CustomSeedPass#99"

    with app.app_context():
        user = UserRepository().get_by_email("customer@demo.local")
        assert user is not None
        assert user.check_password("CustomSeedPass#99")


def test_production_rejects_sqlite_and_mock_backends(monkeypatch):
    _set_valid_prod_env(monkeypatch)
    for forbidden in ("sqlite", "mock"):
        monkeypatch.setenv("DATA_BACKEND", forbidden)
        with pytest.raises(RuntimeError):
            create_app("production")


def test_production_rejects_mock_or_missing_sns(monkeypatch):
    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("NOTIFICATION_BACKEND", "mock")
    with pytest.raises(RuntimeError):
        create_app("production")

    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("SNS_ORDER_TOPIC_ARN", "")
    with pytest.raises(RuntimeError):
        create_app("production")

    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("SNS_ORDER_TOPIC_ARN", "not-a-valid-arn")
    with pytest.raises(RuntimeError):
        create_app("production")


def test_production_rejects_missing_or_weak_secrets(monkeypatch):
    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("SECRET_KEY", "short")
    with pytest.raises(RuntimeError):
        create_app("production")

    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("JWT_SECRET_KEY", "")
    with pytest.raises(RuntimeError):
        create_app("production")


def test_production_startup_validates_all_7_tables_without_creating(monkeypatch):
    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("SEED_DEMO_DATA", "true")

    fake_client = _FakeDynamoClient()
    fake_store = _build_fake_ddb_store(fake_client)
    app = create_app("production", store_override=fake_store, run_startup_check=True)
    assert app.config["SEED_DEMO_DATA"] is False
    assert app.config["NOTIFICATION_BACKEND"] == "sns"
    assert app.config["SNS_ORDER_TOPIC_ARN"] == _VALID_SNS_ARN
    assert len(fake_client.described) == 7
    assert fake_client.created == []
    assert fake_client.deleted == []


def test_production_startup_fails_when_table_missing(monkeypatch):
    _set_valid_prod_env(monkeypatch)

    fake_client = _FakeDynamoClient(missing={"nextgen_food_orders"})
    fake_store = _build_fake_ddb_store(fake_client)
    with pytest.raises(DynamoDBTableMissingError):
        create_app("production", store_override=fake_store, run_startup_check=True)
