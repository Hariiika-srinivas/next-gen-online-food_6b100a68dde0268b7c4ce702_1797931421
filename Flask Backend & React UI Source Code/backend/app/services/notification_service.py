"""Flask Notification Service Wrapper — integrates SNS Notification Integration Module.

Persists notification audit records exclusively to nextgen_food_notifications in DynamoDB
(or DynamoDBLocalMockStore in isolated testing/dev mock mode). Zero SQLite dependency.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
import sys
from typing import Any

from flask import current_app, has_app_context

from app.models.notification import Notification
from app.repositories.notification_repository import NotificationRepository

logger = logging.getLogger(__name__)

# Locate the sibling SkillWallet Deliverable folder: SNS Notification Integration Module/
_REPO_ROOT = Path(__file__).resolve().parents[4]
_SNS_DIR = _REPO_ROOT / "SNS Notification Integration Module"
if _SNS_DIR.is_dir() and str(_SNS_DIR) not in sys.path:
    sys.path.insert(0, str(_SNS_DIR))

from sns_service import (  # noqa: E402
    NotificationService,
    create_notification_adapter,
    is_valid_sns_topic_arn,
)

_notification_repo = NotificationRepository()


def _persist_notification(record: dict[str, Any]) -> None:
    """Persist notification record into nextgen_food_notifications DynamoDB table."""
    order_id = str(record.get("orderId", "")).strip()
    if not order_id:
        return
    try:
        recipient_raw = record.get("recipientId")
        row = Notification(
            notification_id=str(record["notificationId"]),
            order_id=order_id,
            order_number=str(record.get("orderNumber", f"ORD-{order_id}"))[:32],
            event_type=str(record.get("eventType", ""))[:48],
            recipient_role=str(record.get("recipientRole", ""))[:32].upper(),
            recipient_id=str(recipient_raw) if recipient_raw not in (None, "") else None,
            subject=str(record.get("subject", ""))[:120],
            message=str(record.get("message", "")),
            channel=str(record.get("channel", "LOCAL_MOCK"))[:24],
            simulated=bool(record.get("simulated", True)),
            delivery_status=str(record.get("deliveryStatus", "RECORDED_LOCALLY"))[:32],
            message_id=str(record.get("messageId", ""))[:120],
        )
        _notification_repo.save(row)
    except Exception as exc:
        logger.warning("Failed to persist notification audit row to DynamoDB: %s", exc)


def get_notification_mode() -> str:
    if has_app_context():
        if current_app.config.get("TESTING"):
            return "mock"
        mode = (
            current_app.config.get("NOTIFICATION_BACKEND")
            or os.getenv("NOTIFICATION_BACKEND")
            or "mock"
        ).strip().lower()
        topic_arn = (
            current_app.config.get("SNS_ORDER_TOPIC_ARN")
            or os.getenv("SNS_ORDER_TOPIC_ARN")
            or ""
        ).strip()
    else:
        mode = (os.getenv("NOTIFICATION_BACKEND") or "mock").strip().lower()
        topic_arn = (os.getenv("SNS_ORDER_TOPIC_ARN") or "").strip()
    if mode == "sns":
        return "sns" if is_valid_sns_topic_arn(topic_arn) else "unconfigured"
    return "mock"


def dispatch_order_event(
    event: str,
    order_dict: dict[str, Any],
    delivery_dict: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Publish order lifecycle notification via configured SNS or local mock adapter."""
    if has_app_context():
        is_testing = bool(current_app.config.get("TESTING"))
        forced_backend = "mock" if is_testing else str(current_app.config.get("NOTIFICATION_BACKEND") or "mock").strip().lower()
        topic_arn = str(current_app.config.get("SNS_ORDER_TOPIC_ARN") or "").strip()
        region_name = str(current_app.config.get("AWS_REGION") or "ap-south-1").strip()
    else:
        forced_backend = None
        topic_arn = None
        region_name = None

    adapter = create_notification_adapter(
        backend=forced_backend,
        topic_arn=topic_arn,
        region_name=region_name,
        persist_hook=_persist_notification,
    )
    service = NotificationService(adapter=adapter)
    return service.notify_event(event, order_dict, delivery=delivery_dict)
