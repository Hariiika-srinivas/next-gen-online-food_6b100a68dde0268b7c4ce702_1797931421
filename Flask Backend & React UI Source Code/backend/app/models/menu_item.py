from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.models.restaurant import _coerce_bool, _coerce_float, _coerce_int, _coerce_origin, _coerce_str
from app.models.user import new_entity_id, utcnow_iso
from app.utils.availability import evaluate_dish_availability, parse_availability_schedule


@dataclass
class MenuItem:
    id: str = field(default_factory=lambda: new_entity_id("mnu"))
    restaurant_id: str = ""
    name: str = ""
    category: str = "Mains"
    cuisine: str = "Indian"
    cuisine_origin: str = "INDIAN"
    region: str = "North Indian"
    spice_level: str = "Medium"
    portion_info: str = "Serves 1"
    tags: str = ""
    is_trending: bool = False
    description: str = ""
    ingredients: str = ""
    price: float = 0.0
    image_url: str = ""
    is_veg: bool = False
    is_available: bool = True
    availability_schedule: str = ""
    prep_minutes: int = 20
    created_at: str = field(default_factory=utcnow_iso)
    updated_at: str = field(default_factory=utcnow_iso)
    restaurant: Any = None

    def to_item(self) -> dict:
        return {
            "restaurant_id": str(self.restaurant_id),
            "food_item_id": str(self.id),
            "name": self.name,
            "category": _coerce_str(self.category, "Mains"),
            "cuisine": _coerce_str(self.cuisine, "Indian"),
            "cuisine_origin": _coerce_origin(self.cuisine_origin, "INDIAN"),
            "region": _coerce_str(self.region, "North Indian"),
            "spice_level": _coerce_str(self.spice_level, "Medium"),
            "portion_info": _coerce_str(self.portion_info, "Serves 1"),
            "tags": self.tags or "",
            "is_trending": bool(self.is_trending),
            "description": self.description or "",
            "ingredients": self.ingredients or "",
            "price": float(self.price),
            "price_inr": float(self.price),
            "image_url": self.image_url or "",
            "is_veg": bool(self.is_veg),
            "is_available": bool(self.is_available),
            "availability_schedule": self.availability_schedule or "",
            "prep_minutes": int(self.prep_minutes),
            "created_at": self.created_at or utcnow_iso(),
            "updated_at": utcnow_iso(),
        }

    @classmethod
    def from_item(cls, item: dict, restaurant: Any = None) -> "MenuItem":
        raw_tags = item.get("tags", "")
        if isinstance(raw_tags, list):
            tags_str = ",".join(str(t).strip() for t in raw_tags if str(t).strip())
        else:
            tags_str = str(raw_tags or "")
        raw_price = item.get("price") if item.get("price") is not None else item.get("price_inr")
        return cls(
            id=_coerce_str(item.get("food_item_id") or item.get("id")),
            restaurant_id=_coerce_str(item.get("restaurant_id")),
            name=_coerce_str(item.get("name")),
            category=_coerce_str(item.get("category"), "Mains"),
            cuisine=_coerce_str(item.get("cuisine"), "Indian"),
            cuisine_origin=_coerce_origin(item.get("cuisine_origin"), "INDIAN"),
            region=_coerce_str(item.get("region"), "North Indian"),
            spice_level=_coerce_str(item.get("spice_level"), "Medium"),
            portion_info=_coerce_str(item.get("portion_info"), "Serves 1"),
            tags=tags_str,
            is_trending=_coerce_bool(item.get("is_trending"), False),
            description=str(item.get("description") or ""),
            ingredients=str(item.get("ingredients") or ""),
            price=_coerce_float(raw_price, 0.0),
            image_url=_coerce_str(item.get("image_url")),
            is_veg=_coerce_bool(item.get("is_veg"), False),
            is_available=_coerce_bool(item.get("is_available"), True),
            availability_schedule=str(item.get("availability_schedule") or ""),
            prep_minutes=_coerce_int(item.get("prep_minutes"), 20),
            created_at=_coerce_str(item.get("created_at")),
            updated_at=_coerce_str(item.get("updated_at")),
            restaurant=restaurant,
        )

    def to_dict(self) -> dict:
        schedule_windows = parse_availability_schedule(self.availability_schedule)
        availability = evaluate_dish_availability(
            item_is_available=bool(self.is_available),
            item_schedule=schedule_windows,
            restaurant_is_open=bool(self.restaurant.is_open) if self.restaurant else True,
            restaurant_timezone=(self.restaurant.timezone if self.restaurant else "Asia/Kolkata"),
            restaurant_open_time=(self.restaurant.open_time if self.restaurant else "07:00"),
            restaurant_close_time=(self.restaurant.close_time if self.restaurant else "23:00"),
            restaurant_operating_days=(
                self.restaurant.operating_days if self.restaurant else "mon,tue,wed,thu,fri,sat,sun"
            ),
        )
        return {
            "id": self.id,
            "restaurantId": self.restaurant_id,
            "restaurantName": self.restaurant.name if self.restaurant else None,
            "restaurantRating": round(float(self.restaurant.rating), 1) if self.restaurant else 4.5,
            "name": self.name,
            "category": self.category,
            "cuisine": self.cuisine,
            "cuisineOrigin": self.cuisine_origin,
            "region": self.region,
            "spiceLevel": self.spice_level,
            "portionInfo": self.portion_info,
            "tags": [t.strip() for t in (self.tags or "").split(",") if t.strip()],
            "isTrending": bool(self.is_trending),
            "description": self.description,
            "ingredients": self.ingredients or "",
            "price": float(self.price),
            "imageUrl": self.image_url,
            "isVeg": self.is_veg,
            "isAvailable": self.is_available,
            "availabilitySchedule": schedule_windows,
            "availability": availability,
            "prepMinutes": self.prep_minutes,
        }
