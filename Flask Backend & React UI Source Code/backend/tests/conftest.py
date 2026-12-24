import pytest

from app import create_app
from app.extensions import db


@pytest.fixture()
def app():
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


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
