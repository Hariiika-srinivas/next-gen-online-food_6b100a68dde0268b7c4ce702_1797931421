from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from app.models.order_item import OrderItem
from app.models.user import new_entity_id, utcnow_iso


class OrderStatus(str, Enum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    READY_FOR_PICKUP = "READY_FOR_PICKUP"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


@dataclass
class Order:
    id: str = field(default_factory=lambda: new_entity_id("ord"))
    order_number: str = ""
    customer_id: str = ""
    restaurant_id: str = ""
    status: str = OrderStatus.PLACED.value
    payment_method: str = "COD"
    delivery_address: str = ""
    contact_phone: str = ""
    notes: str = ""
    subtotal: float = 0.0
    delivery_fee: float = 0.0
    tax: float = 0.0
    total: float = 0.0
    items: list[OrderItem] = field(default_factory=list)
    created_at: str = field(default_factory=utcnow_iso)
    updated_at: str = field(default_factory=utcnow_iso)
    customer: Any = None
    restaurant: Any = None
    delivery: Any = None
    customer_name: str | None = None
    restaurant_name: str | None = None
    restaurant_address: str | None = None

    def to_item(self) -> dict:
        return {
            "order_id": str(self.id),
            "order_number": self.order_number,
            "customer_id": str(self.customer_id),
            "customer_name": self.customer.full_name if self.customer else self.customer_name,
            "restaurant_id": str(self.restaurant_id),
            "restaurant_name": self.restaurant.name if self.restaurant else self.restaurant_name,
            "restaurant_address": self.restaurant.address if self.restaurant else self.restaurant_address,
            "status": self.status,
            "payment_method": self.payment_method,
            "payment_status": "PENDING" if self.payment_method == "COD" else "AUTHORIZED_DEMO",
            "delivery_address": self.delivery_address,
            "contact_phone": self.contact_phone,
            "notes": self.notes or "",
            "subtotal": float(self.subtotal),
            "delivery_fee": float(self.delivery_fee),
            "tax": float(self.tax),
            "total": float(self.total),
            "total_amount": float(self.total),
            "items": [i.to_item() for i in self.items],
            "created_at": self.created_at or utcnow_iso(),
            "updated_at": utcnow_iso(),
        }

    @classmethod
    def from_item(
        cls,
        item: dict,
        *,
        customer: Any = None,
        restaurant: Any = None,
        delivery: Any = None,
    ) -> "Order":
        oid = str(item.get("order_id") or item.get("id") or "")
        raw_items = item.get("items") or []
        order_items = [
            OrderItem.from_item(entry, order_id=oid) if isinstance(entry, dict) else entry
            for entry in raw_items
        ]
        total_val = item.get("total") if item.get("total") is not None else item.get("total_amount", 0)
        return cls(
            id=oid,
            order_number=str(item.get("order_number") or f"ORD-{oid[-6:].upper()}"),
            customer_id=str(item.get("customer_id") or ""),
            restaurant_id=str(item.get("restaurant_id") or ""),
            status=str(item.get("status") or OrderStatus.PLACED.value).upper(),
            payment_method=str(item.get("payment_method") or "COD"),
            delivery_address=str(item.get("delivery_address") or ""),
            contact_phone=str(item.get("contact_phone") or ""),
            notes=str(item.get("notes") or ""),
            subtotal=float(item.get("subtotal", 0)),
            delivery_fee=float(item.get("delivery_fee", 0)),
            tax=float(item.get("tax", 0)),
            total=float(total_val),
            items=order_items,
            created_at=str(item.get("created_at") or ""),
            updated_at=str(item.get("updated_at") or ""),
            customer=customer,
            restaurant=restaurant,
            delivery=delivery,
            customer_name=item.get("customer_name"),
            restaurant_name=item.get("restaurant_name"),
            restaurant_address=item.get("restaurant_address"),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "orderNumber": self.order_number,
            "customerId": self.customer_id,
            "customerName": self.customer.full_name if self.customer else self.customer_name,
            "restaurantId": self.restaurant_id,
            "restaurantName": self.restaurant.name if self.restaurant else self.restaurant_name,
            "restaurantAddress": self.restaurant.address if self.restaurant else self.restaurant_address,
            "status": self.status,
            "paymentMethod": self.payment_method,
            "deliveryAddress": self.delivery_address,
            "contactPhone": self.contact_phone,
            "notes": self.notes,
            "subtotal": float(self.subtotal),
            "deliveryFee": float(self.delivery_fee),
            "tax": float(self.tax),
            "total": float(self.total),
            "items": [item.to_dict() for item in self.items],
            "delivery": self.delivery.to_dict() if self.delivery else None,
            "createdAt": self.created_at or None,
            "updatedAt": self.updated_at or None,
        }
