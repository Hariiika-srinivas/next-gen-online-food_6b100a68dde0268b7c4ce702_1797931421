"""Amazon SNS Notification Integration Module (Milestone 3).

Supports two interchangeable adapters selected by NOTIFICATION_BACKEND env var:
  - mock (default, Rs. 0 cost): LocalNotificationAdapter records structured
    notifications in memory (and optional JSONL/DB callback) with simulated=True.
  - sns (live AWS): Boto3SNSNotificationAdapter publishes real JSON + human-readable
    messages to Amazon SNS topic ARN configured via SNS_ORDER_TOPIC_ARN.

Never claims a simulated notification is a live AWS SNS publish.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
import json
import logging
import os
import re
from typing import Any, Callable
import uuid

logger = logging.getLogger(__name__)

VALID_RECIPIENT_ROLES = {"CUSTOMER", "RESTAURANT", "DELIVERY_PARTNER"}
VALID_EVENT_TYPES = {
    "ORDER_PLACED",
    "ORDER_CONFIRMED",
    "ORDER_ACCEPTED",
    "ORDER_REJECTED",
    "ORDER_PREPARING",
    "ORDER_READY_FOR_PICKUP",
    "ORDER_CANCELLED",
    "DELIVERY_ASSIGNED",
    "ORDER_PICKED_UP",
    "ORDER_OUT_FOR_DELIVERY",
    "ORDER_DELIVERED",
    "RESTAURANT_NEW_ORDER",
    "RESTAURANT_ACTION_REQUIRED",
    "RESTAURANT_ORDER_CANCELLED",
    "RESTAURANT_PREPARATION_UPDATE",
    "PARTNER_NEW_ASSIGNMENT",
    "PARTNER_PICKUP_INFO",
    "PARTNER_DELIVERY_STATUS",
}


class NotificationValidationError(ValueError):
    """Raised when a notification payload fails validation."""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def validate_notification_payload(payload: dict[str, Any]) -> dict[str, Any]:
    event_type = str(payload.get("eventType", "")).strip().upper()
    if event_type not in VALID_EVENT_TYPES:
        raise NotificationValidationError(f"Unsupported eventType: {event_type}")
    recipient_role = str(payload.get("recipientRole", "")).strip().upper()
    if recipient_role not in VALID_RECIPIENT_ROLES:
        raise NotificationValidationError(f"Unsupported recipientRole: {recipient_role}")
    subject = " ".join(str(payload.get("subject", "")).split())
    message = str(payload.get("message", "")).strip()
    if not subject or not message:
        raise NotificationValidationError("Notification subject and message are required")
    order_id = payload.get("orderId")
    if order_id is None or str(order_id).strip() == "":
        raise NotificationValidationError("orderId is required")

    return {
        "notificationId": str(payload.get("notificationId") or f"ntf_{uuid.uuid4().hex[:12]}"),
        "orderId": str(order_id),
        "orderNumber": str(payload.get("orderNumber") or f"ORD-{order_id}"),
        "eventType": event_type,
        "recipientRole": recipient_role,
        "recipientId": str(payload["recipientId"]) if payload.get("recipientId") is not None else None,
        "subject": subject[:100],  # Amazon SNS Subject max length is 100 chars
        "message": message[:2000],
        "metadata": dict(payload.get("metadata") or {}),
        "createdAt": str(payload.get("createdAt") or utc_now_iso()),
    }


def build_lifecycle_notifications(
    event: str,
    order: dict[str, Any],
    delivery: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build exact customer, restaurant, and delivery partner notifications for an order event."""
    evt = event.strip().upper()
    order_id = order.get("id") or order.get("orderId") or order.get("order_id")
    order_num = str(order.get("orderNumber") or order.get("order_number") or f"ORD-{order_id}")
    rest_name = str(order.get("restaurantName") or order.get("restaurant_name") or "the restaurant")
    rest_addr = str(order.get("restaurantAddress") or order.get("restaurant_address") or "")
    drop_addr = str(order.get("deliveryAddress") or order.get("delivery_address") or "")
    total = float(order.get("total") or order.get("total_amount") or 0)
    customer_id = order.get("customerId") or order.get("customer_id")
    restaurant_id = order.get("restaurantId") or order.get("restaurant_id")
    partner_id = (delivery or {}).get("partnerId") or (delivery or {}).get("partner_id")
    partner_name = (delivery or {}).get("partnerName") or (delivery or {}).get("partner_name") or "A delivery partner"

    common_meta = {
        "orderNumber": order_num,
        "restaurantName": rest_name,
        "totalInr": round(total, 2),
        "status": evt,
    }

    if evt == "PLACED":
        return [
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "ORDER_PLACED",
                "recipientRole": "CUSTOMER",
                "recipientId": customer_id,
                "subject": f"Order {order_num} Confirmed",
                "message": f"Your order {order_num} (Rs. {total:.2f}) has been placed with {rest_name} and is awaiting confirmation.",
                "metadata": common_meta,
            },
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "RESTAURANT_NEW_ORDER",
                "recipientRole": "RESTAURANT",
                "recipientId": restaurant_id,
                "subject": f"New Order {order_num} Action Required",
                "message": f"Incoming order {order_num} totaling Rs. {total:.2f}. Please accept or reject in your kitchen dashboard.",
                "metadata": {**common_meta, "actionRequired": True},
            },
        ]

    if evt == "ACCEPTED":
        return [
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "ORDER_ACCEPTED",
                "recipientRole": "CUSTOMER",
                "recipientId": customer_id,
                "subject": f"Order {order_num} Accepted",
                "message": f"{rest_name} accepted your order {order_num}. Kitchen preparation will begin shortly.",
                "metadata": common_meta,
            },
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "RESTAURANT_PREPARATION_UPDATE",
                "recipientRole": "RESTAURANT",
                "recipientId": restaurant_id,
                "subject": f"Order {order_num} Accepted",
                "message": f"Order {order_num} moved to ACCEPTED. Mark PREPARING when cooking starts.",
                "metadata": common_meta,
            },
        ]

    if evt == "REJECTED":
        return [
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "ORDER_REJECTED",
                "recipientRole": "CUSTOMER",
                "recipientId": customer_id,
                "subject": f"Order {order_num} Rejected",
                "message": f"{rest_name} was unable to accept order {order_num}. No charge has been processed.",
                "metadata": common_meta,
            },
        ]

    if evt == "CANCELLED":
        return [
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "ORDER_CANCELLED",
                "recipientRole": "CUSTOMER",
                "recipientId": customer_id,
                "subject": f"Order {order_num} Cancelled",
                "message": f"Your order {order_num} with {rest_name} has been cancelled.",
                "metadata": common_meta,
            },
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "RESTAURANT_ORDER_CANCELLED",
                "recipientRole": "RESTAURANT",
                "recipientId": restaurant_id,
                "subject": f"Customer Cancelled {order_num}",
                "message": f"Order {order_num} was cancelled by the customer before kitchen dispatch.",
                "metadata": common_meta,
            },
        ]

    if evt == "PREPARING":
        return [
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "ORDER_PREPARING",
                "recipientRole": "CUSTOMER",
                "recipientId": customer_id,
                "subject": f"Preparing Order {order_num}",
                "message": f"{rest_name} has started freshly preparing your order {order_num}.",
                "metadata": common_meta,
            },
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "RESTAURANT_PREPARATION_UPDATE",
                "recipientRole": "RESTAURANT",
                "recipientId": restaurant_id,
                "subject": f"Order {order_num} Preparing",
                "message": f"Order {order_num} is now PREPARING. Mark READY_FOR_PICKUP once packed.",
                "metadata": common_meta,
            },
        ]

    if evt == "READY_FOR_PICKUP":
        return [
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "ORDER_READY_FOR_PICKUP",
                "recipientRole": "CUSTOMER",
                "recipientId": customer_id,
                "subject": f"Order {order_num} Ready for Pickup",
                "message": f"Your order {order_num} from {rest_name} is packed and waiting for a delivery partner.",
                "metadata": common_meta,
            },
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "PARTNER_NEW_ASSIGNMENT",
                "recipientRole": "DELIVERY_PARTNER",
                "recipientId": None,
                "subject": f"Pickup Available: {order_num}",
                "message": f"Order {order_num} is ready at {rest_name} ({rest_addr}) for delivery to {drop_addr}.",
                "metadata": {**common_meta, "pickupAddress": rest_addr, "dropoffAddress": drop_addr},
            },
        ]

    if evt == "ASSIGNED":
        return [
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "DELIVERY_ASSIGNED",
                "recipientRole": "CUSTOMER",
                "recipientId": customer_id,
                "subject": f"Partner Assigned for {order_num}",
                "message": f"{partner_name} has accepted your delivery for order {order_num}.",
                "metadata": {**common_meta, "partnerName": partner_name},
            },
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "PARTNER_PICKUP_INFO",
                "recipientRole": "DELIVERY_PARTNER",
                "recipientId": partner_id,
                "subject": f"Assigned Delivery {order_num}",
                "message": f"Pickup at {rest_name}: {rest_addr}. Dropoff: {drop_addr}.",
                "metadata": {**common_meta, "pickupAddress": rest_addr, "dropoffAddress": drop_addr},
            },
        ]

    if evt == "PICKED_UP":
        return [
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "ORDER_OUT_FOR_DELIVERY",
                "recipientRole": "CUSTOMER",
                "recipientId": customer_id,
                "subject": f"Order {order_num} Out for Delivery",
                "message": f"{partner_name} picked up your order {order_num} from {rest_name} and is on the way to {drop_addr}.",
                "metadata": {**common_meta, "partnerName": partner_name},
            },
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "PARTNER_DELIVERY_STATUS",
                "recipientRole": "DELIVERY_PARTNER",
                "recipientId": partner_id,
                "subject": f"Picked Up {order_num}",
                "message": f"Proceed to dropoff destination: {drop_addr}.",
                "metadata": {**common_meta, "dropoffAddress": drop_addr},
            },
        ]

    if evt == "DELIVERED":
        return [
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "ORDER_DELIVERED",
                "recipientRole": "CUSTOMER",
                "recipientId": customer_id,
                "subject": f"Order {order_num} Delivered",
                "message": f"Your order {order_num} from {rest_name} has been delivered. Enjoy your meal!",
                "metadata": common_meta,
            },
            {
                "orderId": order_id,
                "orderNumber": order_num,
                "eventType": "PARTNER_DELIVERY_STATUS",
                "recipientRole": "DELIVERY_PARTNER",
                "recipientId": partner_id,
                "subject": f"Completed Delivery {order_num}",
                "message": f"Delivery {order_num} marked DELIVERED. Estimated payout: Rs. 45.00.",
                "metadata": {**common_meta, "payoutInr": 45.0},
            },
        ]

    return []


class NotificationAdapter(ABC):
    """Abstract publisher interface."""

    mode: str

    @abstractmethod
    def publish(self, payload: dict[str, Any]) -> dict[str, Any]: ...


class LocalNotificationAdapter(NotificationAdapter):
    """Zero-cost local adapter simulating Amazon SNS topic publishing."""

    mode = "mock"

    def __init__(self, persist_hook: Callable[[dict[str, Any]], None] | None = None) -> None:
        self.history: list[dict[str, Any]] = []
        self._persist_hook = persist_hook

    def publish(self, payload: dict[str, Any]) -> dict[str, Any]:
        record = validate_notification_payload(payload)
        result = {
            **record,
            "channel": "LOCAL_MOCK",
            "simulated": True,
            "messageId": f"mock-sns-{uuid.uuid4().hex[:12]}",
            "deliveryStatus": "RECORDED_LOCALLY",
            "topicArn": None,
        }
        self.history.append(result)
        if self._persist_hook:
            self._persist_hook(result)
        logger.info(
            "[MOCK-SNS] %s -> %s (order=%s, simulated=True)",
            result["eventType"],
            result["recipientRole"],
            result["orderNumber"],
        )
        return result


_SNS_TOPIC_ARN_RE = re.compile(r"^arn:aws:sns:[a-z0-9-]+:\d{12}:[A-Za-z0-9._-]+$")


def is_valid_sns_topic_arn(topic_arn: str | None) -> bool:
    """Validate that topic_arn matches the standard Amazon SNS topic ARN structure."""
    if not topic_arn:
        return False
    return bool(_SNS_TOPIC_ARN_RE.match(topic_arn.strip()))


class Boto3SNSNotificationAdapter(NotificationAdapter):
    """Real Amazon SNS publisher using Boto3 and an IAM role / env credentials."""

    mode = "sns"

    def __init__(
        self,
        topic_arn: str | None = None,
        region_name: str | None = None,
        client: Any | None = None,
        persist_hook: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self.topic_arn = (topic_arn or os.getenv("SNS_ORDER_TOPIC_ARN") or "").strip()
        self.region_name = (region_name or os.getenv("AWS_REGION") or "ap-south-1").strip()
        self._persist_hook = persist_hook
        if not self.topic_arn:
            raise ValueError("SNS_ORDER_TOPIC_ARN is required for live SNS mode")
        if not is_valid_sns_topic_arn(self.topic_arn):
            raise ValueError(
                f"Invalid SNS_ORDER_TOPIC_ARN format: {self.topic_arn!r}. "
                "Expected arn:aws:sns:<region>:<account-id>:<topic-name>."
            )
        if client is not None:
            self._sns = client
        else:
            import boto3  # type: ignore

            self._sns = boto3.client("sns", region_name=self.region_name)

    def publish(self, payload: dict[str, Any]) -> dict[str, Any]:
        record = validate_notification_payload(payload)
        message_attributes = {
            "eventType": {"DataType": "String", "StringValue": record["eventType"]},
            "recipientRole": {"DataType": "String", "StringValue": record["recipientRole"]},
            "orderNumber": {"DataType": "String", "StringValue": record["orderNumber"]},
        }
        structured_json = json.dumps(record)
        body = json.dumps({
            "default": record["message"],
            "email": (
                f"{record['message']}\n\n"
                f"Order: {record['orderNumber']}\n"
                f"Event: {record['eventType']}\n"
                f"Recipient Role: {record['recipientRole']}"
            ),
            "sqs": structured_json,
            "http": structured_json,
            "https": structured_json,
            "lambda": structured_json,
        })
        resp = self._sns.publish(
            TopicArn=self.topic_arn,
            Subject=record["subject"],
            Message=body,
            MessageStructure="json",
            MessageAttributes=message_attributes,
        )
        result = {
            **record,
            "channel": "AWS_SNS",
            "simulated": False,
            "messageId": str(resp.get("MessageId", "")),
            "deliveryStatus": "PUBLISHED_TO_SNS",
            "topicArn": self.topic_arn,
        }
        if self._persist_hook:
            self._persist_hook(result)
        logger.info(
            "[AWS-SNS] Published %s messageId=%s (order=%s)",
            result["eventType"],
            result["messageId"],
            result["orderNumber"],
        )
        return result


class NotificationService:
    """High-level notification orchestrator used by Flask order/delivery services."""

    def __init__(self, adapter: NotificationAdapter | None = None) -> None:
        self.adapter = adapter or create_notification_adapter()

    def notify_event(
        self,
        event: str,
        order: dict[str, Any],
        delivery: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for payload in build_lifecycle_notifications(event, order, delivery=delivery):
            try:
                results.append(self.adapter.publish(payload))
            except Exception as exc:
                # Notification failure must not corrupt an already committed order transaction
                logger.warning("Notification publish failed for %s: %s", event, exc)
                results.append({
                    **payload,
                    "channel": "AWS_SNS" if self.adapter.mode == "sns" else "LOCAL_MOCK",
                    "simulated": self.adapter.mode != "sns",
                    "deliveryStatus": "FAILED",
                    "error": str(exc),
                })
        return results


def create_notification_adapter(
    backend: str | None = None,
    *,
    topic_arn: str | None = None,
    region_name: str | None = None,
    client: Any | None = None,
    persist_hook: Callable[[dict[str, Any]], None] | None = None,
) -> NotificationAdapter:
    """Select local mock (explicit dev/test only) or live AWS SNS adapter.

    Never silently falls back to LocalNotificationAdapter when backend='sns' is selected.
    """
    resolved = (backend or os.getenv("NOTIFICATION_BACKEND") or "mock").strip().lower()
    resolved_arn = (
        topic_arn if topic_arn is not None else (os.getenv("SNS_ORDER_TOPIC_ARN") or "")
    ).strip()
    if resolved == "sns":
        return Boto3SNSNotificationAdapter(
            topic_arn=resolved_arn,
            region_name=region_name,
            client=client,
            persist_hook=persist_hook,
        )
    if resolved == "mock":
        return LocalNotificationAdapter(persist_hook=persist_hook)
    raise ValueError(
        f"Unsupported NOTIFICATION_BACKEND={resolved!r}. Expected 'sns' (production) or 'mock' (dev/test only)."
    )
