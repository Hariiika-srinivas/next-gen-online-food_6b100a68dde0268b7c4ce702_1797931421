from app import create_app
from app.models import User


def test_runtime_env_variables_loaded(monkeypatch, tmp_path):
    db_file = tmp_path / "env_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("JWT_SECRET_KEY", "unit-test-custom-jwt-secret-value")
    monkeypatch.setenv("SEED_DEMO_DATA", "true")
    monkeypatch.setenv("DEMO_USER_PASSWORD", "CustomSeedPass#99")

    app = create_app("development")
    assert app.config["JWT_SECRET_KEY"] == "unit-test-custom-jwt-secret-value"
    assert app.config["SEED_DEMO_DATA"] is True
    assert app.config["DEMO_USER_PASSWORD"] == "CustomSeedPass#99"

    with app.app_context():
        user = User.query.filter_by(email="customer@demo.local").first()
        assert user is not None
        assert user.check_password("CustomSeedPass#99")


def test_production_disables_demo_seeding(monkeypatch, tmp_path):
    db_file = tmp_path / "prod_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SEED_DEMO_DATA", "true")
    monkeypatch.setenv("JWT_SECRET_KEY", "prod-test-jwt-secret-value")

    app = create_app("production")
    assert app.config["SEED_DEMO_DATA"] is False
    with app.app_context():
        assert User.query.filter_by(email="customer@demo.local").first() is None
