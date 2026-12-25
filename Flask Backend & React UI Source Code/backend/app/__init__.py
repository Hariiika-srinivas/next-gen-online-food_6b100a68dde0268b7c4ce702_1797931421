from __future__ import annotations

import logging
import os

from dotenv import load_dotenv
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from app.config import BASE_DIR, CONFIG_MAP, apply_runtime_env
from app.extensions import cors, jwt
from app.routes import (
    auth_bp,
    customer_bp,
    delivery_bp,
    notifications_bp,
    orders_bp,
    restaurant_bp,
)
from app.services.dynamodb_bridge import (
    DuplicateRecordError,
    DynamoDBError,
    DynamoDBTableMissingError,
    DynamoDBValidationError,
    get_nosql_store,
    init_store,
    validate_dynamodb_startup,
)
from app.utils import ApiError


def create_app(
    config_name: str | None = None,
    *,
    store_override=None,
    run_startup_check: bool = True,
) -> Flask:
    """Flask application factory backed exclusively by Amazon DynamoDB in production."""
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

    # Initialize DynamoDB persistence store (no SQLite fallback)
    init_store(app, store_override=store_override)

    # Initialize extensions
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
        from app.config import is_valid_sns_topic_arn
        from app.services.notification_service import get_notification_mode

        configured_data = str(app.config.get("DATA_BACKEND") or "dynamodb").lower()
        configured_notif = str(app.config.get("NOTIFICATION_BACKEND") or "mock").lower()
        topic_arn = str(app.config.get("SNS_ORDER_TOPIC_ARN") or "").strip()
        topic_arn_valid = is_valid_sns_topic_arn(topic_arn)
        active_notif = "mock" if app.config.get("TESTING") else get_notification_mode()

        store = get_nosql_store()
        ddb_health = store.health_check()
        ddb_connected = bool(ddb_health.get("dynamodbConnected"))
        ddb_live = bool(ddb_health.get("liveAws"))
        is_healthy = (
            ddb_connected if configured_data == "dynamodb" else ddb_health.get("status") in {"ok", "mock"}
        )
        if configured_data == "dynamodb" and app.config.get("ENV_NAME") == "production":
            is_healthy = is_healthy and active_notif == "sns" and topic_arn_valid

        payload = {
            "status": "ok" if is_healthy else "degraded",
            "service": "next-gen-online-food-api",
            "framework": "flask",
            "milestone": "1-6",
            "environment": app.config.get("ENV_NAME", "development"),
            "database": configured_data,
            "dataBackend": configured_data,
            "dynamodbConnected": ddb_connected,
            "dynamodbStatus": ddb_health.get("status"),
            "dynamodbTablesVerified": ddb_health.get("tablesVerified", []),
            "dynamodbTablesMissing": ddb_health.get("tablesMissing", []),
            "tablePrefix": app.config.get("DYNAMODB_TABLE_PREFIX", "nextgen_food_"),
            "endpointMode": "custom" if app.config.get("DYNAMODB_ENDPOINT_URL") else "aws-default",
            "configuredNotificationBackend": configured_notif,
            "notificationBackend": active_notif,
            "awsRegion": app.config.get("AWS_REGION", "ap-south-1"),
            "iamRole": "FoodDeliveryEC2Role",
            "snsTopicName": os.getenv("SNS_TOPIC_NAME", "nextgen-food-order-events"),
            "snsTopicConfigured": bool(topic_arn),
            "snsTopicArnValid": topic_arn_valid,
            # Never claim AWS is live just because env vars are set; require real DynamoDB connectivity check
            "awsLive": ddb_live,
        }
        if not is_healthy and ddb_health.get("error"):
            payload["error"] = ddb_health["error"]
        return jsonify(payload), (200 if is_healthy else 503)

    # Startup validation: verify DynamoDB access and all 7 required tables exist (never creates/deletes tables)
    should_validate = (
        run_startup_check
        and not app.config.get("SKIP_DYNAMODB_STARTUP_CHECK")
        and app.config.get("DATA_BACKEND") == "dynamodb"
    )
    if should_validate:
        with app.app_context():
            validate_dynamodb_startup(app)

    if app.config.get("SEED_DEMO_DATA") and app.config.get("ENV_NAME") != "production":
        with app.app_context():
            from app.services.seed_service import seed_demo_data

            seed_result = seed_demo_data()
            app.logger.info("Demo seed check completed: %s", seed_result)

    return app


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

    @app.errorhandler(DuplicateRecordError)
    def handle_duplicate_error(error: DuplicateRecordError):
        return jsonify({"error": str(error)}), 409

    @app.errorhandler(DynamoDBValidationError)
    def handle_ddb_validation_error(error: DynamoDBValidationError):
        return jsonify({"error": str(error)}), 400

    @app.errorhandler(DynamoDBTableMissingError)
    def handle_ddb_table_missing(error: DynamoDBTableMissingError):
        app.logger.error("DynamoDB table missing or inactive: %s", error)
        return jsonify({
            "error": "Required DynamoDB tables are missing or unavailable",
            "backend": "dynamodb",
        }), 503

    @app.errorhandler(DynamoDBError)
    def handle_ddb_error(error: DynamoDBError):
        app.logger.error("DynamoDB service error: %s", error)
        return jsonify({
            "error": "DynamoDB service is temporarily unavailable",
            "backend": "dynamodb",
        }), 503

    @app.errorhandler(HTTPException)
    def handle_http_exception(error: HTTPException):
        return jsonify({"error": error.description or error.name}), error.code or 500

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        exc_name = type(error).__name__
        if exc_name in {"ClientError", "BotoCoreError", "EndpointConnectionError", "NoCredentialsError"}:
            app.logger.error("AWS DynamoDB runtime failure (%s): %s", exc_name, error)
            return jsonify({
                "error": "DynamoDB service is unavailable. Verify EC2 IAM role FoodDeliveryEC2Role, region, and table access.",
                "backend": "dynamodb",
            }), 503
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
