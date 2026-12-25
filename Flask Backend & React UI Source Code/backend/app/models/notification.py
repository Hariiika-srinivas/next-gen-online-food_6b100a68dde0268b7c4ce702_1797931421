from __future__ import annotations

from dataclasses import dataclass, field

from app.models.user import new_entity_id, utcnow_iso


@dataclass
class Notification:
    notification_id: str = field(default_factory=lambda: new_entity_id("ntf"))
    order_id: str = ""
    order_number: str = ""
    event_type: str = ""
    recipient_role: str = ""
    recipient_id: str | None = None
    subject: str = ""
    message: str = ""
    channel: str = "LOCAL_MOCK"
    simulated: bool = True
    delivery_status: str = "RECORDED_LOCALLY"
    message_id: str = ""
    created_at: str = field(default_factory=utcnow_iso)

    @property
    def id(self) -> str:
        return self.notification_id

    def to_item(self) -> dict:
        return {
            "order_id": str(self.order_id),
            "notification_id": str(self.notification_id),
            "order_number": self.order_number,
            "event_type": self.event_type,
            "recipient_role": str(self.recipient_role).upper(),
            "recipient_id": str(self.recipient_id) if self.recipient_id not in (None, "") else None,
            "subject": self.subject,
            "message": self.message,
            "channel": self.channel,
            "simulated": bool(self.simulated),
            "delivery_status": self.delivery_status,
            "message_id": self.message_id,
            "created_at": self.created_at or utcnow_iso(),
        }

    @classmethod
    def from_item(cls, item: dict) -> "Notification":
        rec_id = item.get("recipient_id")
        return cls(
            notification_id=str(item.get("notification_id") or item.get("id") or ""),
            order_id=str(item.get("order_id") or ""),
            order_number=str(item.get("order_number") or ""),
            event_type=str(item.get("event_type") or ""),
            recipient_role=str(item.get("recipient_role") or "").upper(),
            recipient_id=str(rec_id) if rec_id not in (None, "") else None,
            subject=str(item.get("subject") or ""),
            message=str(item.get("message") or ""),
            channel=str(item.get("channel") or "LOCAL_MOCK"),
            simulated=bool(item.get("simulated", True)),
            delivery_status=str(item.get("delivery_status") or "RECORDED_LOCALLY"),
            message_id=str(item.get("message_id") or ""),
            created_at=str(item.get("created_at") or ""),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.notification_id,
            "notificationId": self.notification_id,
            "orderId": self.order_id,
            "orderNumber": self.order_number,
            "eventType": self.event_type,
            "recipientRole": self.recipient_role,
            "recipientId": self.recipient_id,
            "subject": self.subject,
            "message": self.message,
            "channel": self.channel,
            "simulated": bool(self.simulated),
            "deliveryStatus": self.delivery_status,
            "messageId": self.message_id,
            "createdAt": self.created_at or None,
        }
