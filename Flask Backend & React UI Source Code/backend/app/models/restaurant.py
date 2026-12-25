from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.models.user import new_entity_id, utcnow_iso


def _coerce_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"false", "0", "no", "off", ""}:
            return False
        if lowered in {"true", "1", "yes", "on"}:
            return True
    return bool(value)


def _coerce_float(value: Any, default: float) -> float:
    if value is None or value == "":
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _coerce_int(value: Any, default: int) -> int:
    if value is None or value == "":
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _coerce_origin(value: Any, default: str = "INDIAN") -> str:
    cleaned = str(value).strip().upper() if value is not None else ""
    return cleaned if cleaned in {"INDIAN", "INTERNATIONAL"} else default


def _coerce_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    cleaned = str(value).strip()
    return cleaned if cleaned else default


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
            "cuisine": _coerce_str(self.cuisine, "Multi-Cuisine"),
            "cuisine_origin": _coerce_origin(self.cuisine_origin, "INDIAN"),
            "region": _coerce_str(self.region, "North Indian"),
            "country_or_state": _coerce_str(self.country_or_state, "India"),
            "description": self.description or "",
            "address": self.address,
            "phone": self.phone or "",
            "image_url": self.image_url or "",
            "rating": float(self.rating),
            "delivery_time_mins": int(self.delivery_time_mins),
            "is_open": bool(self.is_open),
            "timezone": _coerce_str(self.timezone, "Asia/Kolkata"),
            "open_time": _coerce_str(self.open_time, "07:00"),
            "close_time": _coerce_str(self.close_time, "23:00"),
            "operating_days": _coerce_str(self.operating_days, "mon,tue,wed,thu,fri,sat,sun"),
            "created_at": self.created_at or utcnow_iso(),
            "updated_at": utcnow_iso(),
        }

    @classmethod
    def from_item(cls, item: dict, menu_items: list[Any] | None = None) -> "Restaurant":
        raw_days = item.get("operating_days", "mon,tue,wed,thu,fri,sat,sun")
        if isinstance(raw_days, list):
            days_str = ",".join(str(d).strip() for d in raw_days if str(d).strip())
        else:
            days_str = _coerce_str(raw_days, "mon,tue,wed,thu,fri,sat,sun")
        return cls(
            id=_coerce_str(item.get("restaurant_id") or item.get("id")),
            owner_id=_coerce_str(item.get("owner_id")),
            name=_coerce_str(item.get("name")),
            cuisine=_coerce_str(item.get("cuisine"), "Multi-Cuisine"),
            cuisine_origin=_coerce_origin(item.get("cuisine_origin"), "INDIAN"),
            region=_coerce_str(item.get("region"), "North Indian"),
            country_or_state=_coerce_str(item.get("country_or_state"), "India"),
            description=str(item.get("description") or ""),
            address=_coerce_str(item.get("address")),
            phone=_coerce_str(item.get("phone")),
            image_url=_coerce_str(item.get("image_url")),
            rating=_coerce_float(item.get("rating"), 4.5),
            delivery_time_mins=_coerce_int(item.get("delivery_time_mins"), 30),
            is_open=_coerce_bool(item.get("is_open"), True),
            timezone=_coerce_str(item.get("timezone"), "Asia/Kolkata"),
            open_time=_coerce_str(item.get("open_time"), "07:00"),
            close_time=_coerce_str(item.get("close_time"), "23:00"),
            operating_days=days_str,
            created_at=_coerce_str(item.get("created_at")),
            updated_at=_coerce_str(item.get("updated_at")),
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
