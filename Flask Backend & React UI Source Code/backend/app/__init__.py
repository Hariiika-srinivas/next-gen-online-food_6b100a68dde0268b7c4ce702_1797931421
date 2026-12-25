import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from app.config import BASE_DIR, CONFIG_MAP, apply_runtime_env
from app.extensions import cors, db, jwt
from app.routes import (
    auth_bp,
    customer_bp,
    delivery_bp,
    notifications_bp,
    orders_bp,
    restaurant_bp,
)
from app.utils import ApiError


def create_app(config_name: str | None = None) -> Flask:
    """Flask application factory."""
    load_dotenv(BASE_DIR / ".env", override=False)

    app = Flask(__name__)

    env_name = config_name or os.getenv("FLASK_ENV", "development")
    config_class = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])
    app.config.from_object(config_class)
    used_ephemeral_jwt = apply_runtime_env(app)

    _configure_logging(app)
    if used_ephemeral_jwt:
        app.logger.warning(
            "JWT_SECRET_KEY is not set; using an ephemeral key. Tokens will invalidate on restart."
        )
    _ensure_sqlite_dir(app.config["SQLALCHEMY_DATABASE_URI"])

    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=False,
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(customer_bp, url_prefix="/api/customer")
    app.register_blueprint(restaurant_bp, url_prefix="/api/restaurant")
    app.register_blueprint(delivery_bp, url_prefix="/api/delivery")
    app.register_blueprint(orders_bp, url_prefix="/api/orders")
    app.register_blueprint(notifications_bp, url_prefix="/api/notifications")

    _register_error_handlers(app)
    _register_jwt_handlers(app)

    @app.get("/api/health")
    def health_check():
        from app.services.dynamodb_bridge import get_active_data_backend
        from app.services.notification_service import get_notification_mode

        configured_data = (app.config.get("DATA_BACKEND") or get_active_data_backend()).lower()
        configured_notif = (app.config.get("NOTIFICATION_BACKEND") or "mock").lower()
        topic_arn = (app.config.get("SNS_ORDER_TOPIC_ARN") or "").strip()
        active_notif = (
            "mock"
            if app.config.get("TESTING")
            else ("sns" if configured_notif == "sns" and topic_arn else get_notification_mode())
        )
        return jsonify({
            "status": "ok",
            "service": "next-gen-online-food-api",
            "framework": "flask",
            "milestone": "1-6",
            "environment": app.config.get("ENV_NAME", "development"),
            "database": "dynamodb" if configured_data == "dynamodb" else "sqlite",
            "dataBackend": configured_data,
            "activeOrmDatabase": "sqlite",
            "configuredNotificationBackend": configured_notif,
            "notificationBackend": active_notif,
            "awsRegion": app.config.get("AWS_REGION", "ap-south-1"),
            "iamRole": "FoodDeliveryEC2Role",
            "snsTopicName": os.getenv("SNS_TOPIC_NAME", "nextgen-food-order-events"),
            "snsTopicConfigured": bool(topic_arn),
            "awsLive": configured_data == "dynamodb" or active_notif == "sns",
        }), 200

    with app.app_context():
        # Import models so metadata is registered before create_all
        from app import models  # noqa: F401

        db.create_all()
        _ensure_schema_columns()

        if app.config.get("SEED_DEMO_DATA") and app.config.get("ENV_NAME") != "production":
            from app.services.seed_service import seed_demo_data

            seed_result = seed_demo_data()
            app.logger.info("Demo seed check completed: %s", seed_result)

    return app


def _ensure_schema_columns() -> None:
    """Safely add new columns to existing SQLite tables without dropping data."""
    from sqlalchemy import inspect, text

    inspector = inspect(db.engine)
    migrations = {
        "restaurants": [
            ("cuisine_origin", "VARCHAR(20) NOT NULL DEFAULT 'INDIAN'"),
            ("region", "VARCHAR(60) NOT NULL DEFAULT 'North Indian'"),
            ("country_or_state", "VARCHAR(60) NOT NULL DEFAULT 'India'"),
            ("timezone", "VARCHAR(64) NOT NULL DEFAULT 'Asia/Kolkata'"),
            ("open_time", "VARCHAR(8) NOT NULL DEFAULT '07:00'"),
            ("close_time", "VARCHAR(8) NOT NULL DEFAULT '23:00'"),
            ("operating_days", "VARCHAR(40) NOT NULL DEFAULT 'mon,tue,wed,thu,fri,sat,sun'"),
        ],
        "menu_items": [
            ("cuisine", "VARCHAR(60) NOT NULL DEFAULT 'Indian'"),
            ("cuisine_origin", "VARCHAR(20) NOT NULL DEFAULT 'INDIAN'"),
            ("region", "VARCHAR(60) NOT NULL DEFAULT 'North Indian'"),
            ("spice_level", "VARCHAR(20) NOT NULL DEFAULT 'Medium'"),
            ("portion_info", "VARCHAR(80) NOT NULL DEFAULT 'Serves 1'"),
            ("tags", "VARCHAR(255) NOT NULL DEFAULT ''"),
            ("is_trending", "BOOLEAN NOT NULL DEFAULT 0"),
            ("ingredients", "TEXT NOT NULL DEFAULT ''"),
            ("availability_schedule", "TEXT NOT NULL DEFAULT ''"),
        ],
    }

    with db.engine.begin() as conn:
        for table_name, columns in migrations.items():
            if not inspector.has_table(table_name):
                continue
            existing = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_def in columns:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))


def _ensure_sqlite_dir(uri: str) -> None:
    prefix = "sqlite:///"
    if uri.startswith(prefix) and not uri.endswith(":memory:"):
        db_path = Path(uri[len(prefix):])
        db_path.parent.mkdir(parents=True, exist_ok=True)


def _configure_logging(app: Flask) -> None:
    level = logging.DEBUG if app.debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return jsonify(error.to_dict()), error.status_code

    @app.errorhandler(HTTPException)
    def handle_http_exception(error: HTTPException):
        return jsonify({"error": error.description or error.name}), error.code or 500

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        app.logger.exception("Unhandled server error: %s", error)
        return jsonify({"error": "An unexpected server error occurred"}), 500


def _register_jwt_handlers(app: Flask) -> None:
    @jwt.unauthorized_loader
    def missing_token_callback(_reason: str):
        return jsonify({"error": "Authentication token is required"}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(_reason: str):
        return jsonify({"error": "Invalid authentication token"}), 401

    @jwt.expired_token_loader
    def expired_token_callback(_jwt_header, _jwt_payload):
        return jsonify({"error": "Authentication token has expired"}), 401

    @jwt.revoked_token_loader
    def revoked_token_callback(_jwt_header, _jwt_payload):
        return jsonify({"error": "Authentication token has been revoked"}), 401
