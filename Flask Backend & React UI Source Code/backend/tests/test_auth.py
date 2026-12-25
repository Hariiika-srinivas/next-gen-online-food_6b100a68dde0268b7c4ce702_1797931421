from app.repositories import UserRepository
from app.services.dynamodb_bridge import get_nosql_store
from tests.conftest import auth_headers, register_user


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "ok"
    assert body["database"] == "mock"
    assert body["dataBackend"] == "mock"
    assert body["dynamodbConnected"] is False
    assert body["awsLive"] is False


def test_registration_hashes_password_and_rejects_duplicate(app, client):
    data = register_user(client, "Priya Nair", "priya@example.com", "SecurePass1!", "CUSTOMER")
    assert data["user"]["email"] == "priya@example.com"
    assert "password_hash" not in data["user"]

    with app.app_context():
        user = UserRepository().get_by_email("priya@example.com")
        assert user is not None
        assert user.password_hash != "SecurePass1!"
        assert user.check_password("SecurePass1!")

    dup = client.post(
        "/api/auth/register",
        json={
            "fullName": "Priya Two",
            "email": "priya@example.com",
            "password": "AnotherPassword1!",
            "role": "CUSTOMER",
        },
    )
    assert dup.status_code == 409


def test_login_and_logout_revokes_jwt(app, client):
    from flask_jwt_extended import decode_token

    register_user(client, "Kiran Das", "kiran@example.com", "StrongPass9!", "CUSTOMER")

    bad_login = client.post(
        "/api/auth/login", json={"email": "kiran@example.com", "password": "WrongPassword"}
    )
    assert bad_login.status_code == 401

    login = client.post(
        "/api/auth/login", json={"email": "kiran@example.com", "password": "StrongPass9!"}
    )
    assert login.status_code == 200
    token = login.get_json()["token"]

    me = client.get("/api/auth/me", headers=auth_headers(token))
    assert me.status_code == 200

    logout = client.post("/api/auth/logout", headers=auth_headers(token))
    assert logout.status_code == 200

    with app.app_context():
        jti = decode_token(token)["jti"]
        assert get_nosql_store().is_token_revoked(str(jti)) is True

    me_after = client.get("/api/auth/me", headers=auth_headers(token))
    assert me_after.status_code == 401
