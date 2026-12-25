from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from app.models.user import new_entity_id, utcnow_iso


class DeliveryStatus(str, Enum):
    ASSIGNED = "ASSIGNED"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"


@dataclass
class Delivery:
    id: str = field(default_factory=lambda: new_entity_id("dlv"))
    order_id: str = ""
    partner_id: str = ""
    status: str = DeliveryStatus.ASSIGNED.value
    pickup_address: str = ""
    dropoff_address: str = ""
    assigned_at: str = field(default_factory=utcnow_iso)
    picked_up_at: str | None = None
    delivered_at: str | None = None
    partner_name: str | None = None
    partner_phone: str | None = None
    order: Any = None
    partner: Any = None

    def to_item(self) -> dict:
        return {
            "delivery_id": str(self.id),
            "order_id": str(self.order_id),
            "partner_id": str(self.partner_id),
            "partner_name": self.partner.full_name if self.partner else self.partner_name,
            "partner_phone": self.partner.phone if self.partner else self.partner_phone,
            "status": self.status,
            "pickup_address": self.pickup_address,
            "delivery_address": self.dropoff_address,
            "dropoff_address": self.dropoff_address,
            "assigned_at": self.assigned_at or utcnow_iso(),
            "picked_up_at": self.picked_up_at,
            "delivered_at": self.delivered_at,
            "completed_at": self.delivered_at,
        }

    @classmethod
    def from_item(cls, item: dict, *, order: Any = None, partner: Any = None) -> "Delivery":
        return cls(
            id=str(item.get("delivery_id") or item.get("id") or ""),
            order_id=str(item.get("order_id") or ""),
            partner_id=str(item.get("partner_id") or ""),
            status=str(item.get("status") or DeliveryStatus.ASSIGNED.value).upper(),
            pickup_address=str(item.get("pickup_address") or ""),
            dropoff_address=str(item.get("dropoff_address") or item.get("delivery_address") or ""),
            assigned_at=str(item.get("assigned_at") or ""),
            picked_up_at=item.get("picked_up_at"),
            delivered_at=item.get("delivered_at") or item.get("completed_at"),
            partner_name=item.get("partner_name"),
            partner_phone=item.get("partner_phone"),
            order=order,
            partner=partner,
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "orderId": self.order_id,
            "partnerId": self.partner_id,
            "partnerName": self.partner.full_name if self.partner else self.partner_name,
            "partnerPhone": self.partner.phone if self.partner else self.partner_phone,
            "status": self.status,
            "pickupAddress": self.pickup_address,
            "dropoffAddress": self.dropoff_address,
            "assignedAt": self.assigned_at or None,
            "pickedUpAt": self.picked_up_at,
            "deliveredAt": self.delivered_at,
        }
