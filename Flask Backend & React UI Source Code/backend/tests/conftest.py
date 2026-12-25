import pytest

from app import create_app
from app.services.dynamodb_bridge import reset_store


@pytest.fixture()
def app():
    reset_store()
    application = create_app("testing")
    with application.app_context():
        yield application
    reset_store(application)


@pytest.fixture()
def client(app):
    return app.test_client()


def register_user(client, full_name, email, password, role, **extra):
    payload = {
        "fullName": full_name,
        "email": email,
        "password": password,
        "role": role,
        **extra,
    }
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 201, res.get_json()
    return res.get_json()


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
