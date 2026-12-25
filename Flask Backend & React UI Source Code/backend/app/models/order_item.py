from __future__ import annotations

from dataclasses import dataclass, field

from app.models.user import new_entity_id


@dataclass
class OrderItem:
    id: str = field(default_factory=lambda: new_entity_id("oit"))
    order_id: str = ""
    menu_item_id: str | None = None
    item_name: str = ""
    unit_price: float = 0.0
    quantity: int = 1
    line_total: float = 0.0
    image_url: str | None = None

    def to_item(self) -> dict:
        return {
            "item_id": str(self.id),
            "menu_item_id": str(self.menu_item_id) if self.menu_item_id is not None else None,
            "item_name": self.item_name,
            "unit_price": float(self.unit_price),
            "quantity": int(self.quantity),
            "line_total": float(self.line_total),
            "image_url": self.image_url,
        }

    @classmethod
    def from_item(cls, item: dict, order_id: str = "") -> "OrderItem":
        return cls(
            id=str(item.get("item_id") or item.get("id") or new_entity_id("oit")),
            order_id=str(order_id or item.get("order_id") or ""),
            menu_item_id=str(item["menu_item_id"]) if item.get("menu_item_id") is not None else None,
            item_name=str(item.get("item_name") or item.get("name") or ""),
            unit_price=float(item.get("unit_price") or item.get("unitPrice") or 0),
            quantity=int(item.get("quantity") or 1),
            line_total=float(item.get("line_total") or item.get("lineTotal") or 0),
            image_url=item.get("image_url") or item.get("imageUrl"),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "menuItemId": self.menu_item_id,
            "name": self.item_name,
            "unitPrice": float(self.unit_price),
            "quantity": self.quantity,
            "lineTotal": float(self.line_total),
            "imageUrl": self.image_url,
        }
