"""Flask Notification Service Wrapper — integrates SNS Notification Integration Module."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import sys
from typing import Any

from flask import current_app, has_app_context

from app.extensions import db
from app.models.notification import Notification

logger = logging.getLogger(__name__)

# Locate the sibling SkillWallet Deliverable folder: SNS Notification Integration Module/
_REPO_ROOT = Path(__file__).resolve().parents[4]
_SNS_DIR = _REPO_ROOT / "SNS Notification Integration Module"
if _SNS_DIR.is_dir() and str(_SNS_DIR) not in sys.path:
    sys.path.insert(0, str(_SNS_DIR))

from sns_service import NotificationService, create_notification_adapter  # noqa: E402


def _persist_notification(record: dict[str, Any]) -> None:
    """Persist notification record into the local database for UI & audit visibility."""
    try:
        order_id = int(record["orderId"])
    except (TypeError, ValueError):
        return
    try:
        existing = Notification.query.filter_by(notification_id=record["notificationId"]).first()
        if existing:
            return
        recipient_id_raw = record.get("recipientId")
        recipient_id = int(recipient_id_raw) if recipient_id_raw not in (None, "") else None
        row = Notification(
            notification_id=record["notificationId"],
            order_id=order_id,
            order_number=str(record.get("orderNumber", f"ORD-{order_id}"))[:32],
            event_type=str(record.get("eventType", ""))[:48],
            recipient_role=str(record.get("recipientRole", ""))[:32],
            recipient_id=recipient_id,
            subject=str(record.get("subject", ""))[:120],
            message=str(record.get("message", "")),
            channel=str(record.get("channel", "LOCAL_MOCK"))[:24],
            simulated=bool(record.get("simulated", True)),
            delivery_status=str(record.get("deliveryStatus", "RECORDED_LOCALLY"))[:32],
            message_id=str(record.get("messageId", ""))[:120],
        )
        db.session.add(row)
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        logger.warning("Failed to persist notification audit row: %s", exc)


def get_notification_mode() -> str:
    if has_app_context() and current_app.config.get("TESTING"):
        return "mock"
    mode = (os.getenv("NOTIFICATION_BACKEND") or "mock").strip().lower()
    topic_arn = (os.getenv("SNS_ORDER_TOPIC_ARN") or "").strip()
    if mode == "sns" and topic_arn:
        return "sns"
    return "mock"


def dispatch_order_event(
    event: str,
    order_dict: dict[str, Any],
    delivery_dict: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Publish order lifecycle notification via configured SNS or local mock adapter."""
    forced_backend = "mock" if (has_app_context() and current_app.config.get("TESTING")) else None
    adapter = create_notification_adapter(backend=forced_backend, persist_hook=_persist_notification)
    service = NotificationService(adapter=adapter)
    return service.notify_event(event, order_dict, delivery=delivery_dict)
