from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.models.user import new_entity_id, utcnow_iso


@dataclass
class Restaurant:
    id: str = field(default_factory=lambda: new_entity_id("rst"))
    owner_id: str = ""
    name: str = ""
    cuisine: str = "Multi-Cuisine"
    cuisine_origin: str = "INDIAN"
    region: str = "North Indian"
    country_or_state: str = "India"
    description: str = ""
    address: str = ""
    phone: str = ""
    image_url: str = ""
    rating: float = 4.5
    delivery_time_mins: int = 30
    is_open: bool = True
    timezone: str = "Asia/Kolkata"
    open_time: str = "07:00"
    close_time: str = "23:00"
    operating_days: str = "mon,tue,wed,thu,fri,sat,sun"
    created_at: str = field(default_factory=utcnow_iso)
    updated_at: str = field(default_factory=utcnow_iso)
    menu_items: list[Any] = field(default_factory=list)

    def to_item(self) -> dict:
        return {
            "restaurant_id": str(self.id),
            "owner_id": str(self.owner_id),
            "name": self.name,
            "cuisine": self.cuisine,
            "cuisine_origin": (self.cuisine_origin or "INDIAN").upper(),
            "region": self.region or "North Indian",
            "country_or_state": self.country_or_state or "India",
            "description": self.description or "",
            "address": self.address,
            "phone": self.phone or "",
            "image_url": self.image_url or "",
            "rating": float(self.rating),
            "delivery_time_mins": int(self.delivery_time_mins),
            "is_open": bool(self.is_open),
            "timezone": self.timezone or "Asia/Kolkata",
            "open_time": self.open_time or "07:00",
            "close_time": self.close_time or "23:00",
            "operating_days": self.operating_days or "mon,tue,wed,thu,fri,sat,sun",
            "created_at": self.created_at or utcnow_iso(),
            "updated_at": utcnow_iso(),
        }

    @classmethod
    def from_item(cls, item: dict, menu_items: list[Any] | None = None) -> "Restaurant":
        raw_days = item.get("operating_days", "mon,tue,wed,thu,fri,sat,sun")
        if isinstance(raw_days, list):
            days_str = ",".join(str(d).strip() for d in raw_days if str(d).strip())
        else:
            days_str = str(raw_days or "mon,tue,wed,thu,fri,sat,sun")
        return cls(
            id=str(item.get("restaurant_id") or item.get("id") or ""),
            owner_id=str(item.get("owner_id") or ""),
            name=str(item.get("name") or ""),
            cuisine=str(item.get("cuisine") or "Multi-Cuisine"),
            cuisine_origin=str(item.get("cuisine_origin") or "INDIAN").upper(),
            region=str(item.get("region") or "North Indian"),
            country_or_state=str(item.get("country_or_state") or "India"),
            description=str(item.get("description") or ""),
            address=str(item.get("address") or ""),
            phone=str(item.get("phone") or ""),
            image_url=str(item.get("image_url") or ""),
            rating=float(item.get("rating", 4.5)),
            delivery_time_mins=int(item.get("delivery_time_mins", 30)),
            is_open=bool(item.get("is_open", True)),
            timezone=str(item.get("timezone") or "Asia/Kolkata"),
            open_time=str(item.get("open_time") or "07:00"),
            close_time=str(item.get("close_time") or "23:00"),
            operating_days=days_str,
            created_at=str(item.get("created_at") or ""),
            updated_at=str(item.get("updated_at") or ""),
            menu_items=list(menu_items or []),
        )

    def to_dict(self, include_menu: bool = False) -> dict:
        payload = {
            "id": self.id,
            "ownerId": self.owner_id,
            "name": self.name,
            "cuisine": self.cuisine,
            "cuisineOrigin": self.cuisine_origin,
            "region": self.region,
            "countryOrState": self.country_or_state,
            "description": self.description,
            "address": self.address,
            "phone": self.phone,
            "imageUrl": self.image_url,
            "rating": round(float(self.rating), 1),
            "deliveryTimeMins": self.delivery_time_mins,
            "isOpen": self.is_open,
            "timezone": self.timezone or "Asia/Kolkata",
            "openTime": self.open_time or "07:00",
            "closeTime": self.close_time or "23:00",
            "operatingDays": [
                d.strip()
                for d in (self.operating_days or "mon,tue,wed,thu,fri,sat,sun").split(",")
                if d.strip()
            ],
            "menuCount": len(self.menu_items),
            "createdAt": self.created_at or None,
        }
        if include_menu:
            payload["menuItems"] = [item.to_dict() for item in self.menu_items]
        return payload
