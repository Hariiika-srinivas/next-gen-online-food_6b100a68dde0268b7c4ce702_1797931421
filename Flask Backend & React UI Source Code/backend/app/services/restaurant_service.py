from app.models import MenuItem, OrderStatus, Restaurant, User
from app.repositories import OrderRepository, RestaurantRepository
from app.utils import ApiError, require_fields, validate_non_negative_number, validate_positive_int
from app.utils.availability import get_safe_timezone, is_valid_time_hhmm, parse_days, validate_schedule_payload


class RestaurantService:
    def __init__(self):
        self.restaurants = RestaurantRepository()
        self.orders = OrderRepository()

    def get_owned_restaurant(self, owner: User) -> Restaurant:
        restaurant = self.restaurants.get_by_owner(owner.id)
        if not restaurant:
            raise ApiError("No restaurant profile found for this account", 404)
        return restaurant

    def update_profile(self, owner: User, data: dict) -> Restaurant:
        restaurant = self.get_owned_restaurant(owner)
        if "name" in data and str(data["name"]).strip():
            new_name = str(data["name"]).strip()
            existing = Restaurant.query.filter(
                Restaurant.name == new_name, Restaurant.id != restaurant.id
            ).first()
            if existing:
                raise ApiError("Another restaurant already uses this name", 409)
            restaurant.name = new_name
        if "cuisine" in data and str(data["cuisine"]).strip():
            restaurant.cuisine = str(data["cuisine"]).strip()
        if "region" in data and str(data["region"]).strip():
            restaurant.region = str(data["region"]).strip()
        if "cuisineOrigin" in data and str(data["cuisineOrigin"]).strip().upper() in {"INDIAN", "INTERNATIONAL"}:
            restaurant.cuisine_origin = str(data["cuisineOrigin"]).strip().upper()
        if "countryOrState" in data and str(data["countryOrState"]).strip():
            restaurant.country_or_state = str(data["countryOrState"]).strip()
        if "description" in data:
            restaurant.description = str(data["description"]).strip()
        if "address" in data and str(data["address"]).strip():
            restaurant.address = str(data["address"]).strip()
        if "phone" in data:
            restaurant.phone = str(data["phone"]).strip()
        if "deliveryTimeMins" in data:
            restaurant.delivery_time_mins = validate_positive_int(
                data["deliveryTimeMins"], "deliveryTimeMins", max_value=180
            )
        if "isOpen" in data:
            restaurant.is_open = bool(data["isOpen"])
        if "timezone" in data and str(data["timezone"]).strip():
            restaurant.timezone = get_safe_timezone(str(data["timezone"]).strip())
        if "openTime" in data and str(data["openTime"]).strip():
            if not is_valid_time_hhmm(str(data["openTime"]).strip()):
                raise ApiError("openTime must be in HH:MM format", 400)
            restaurant.open_time = str(data["openTime"]).strip()
        if "closeTime" in data and str(data["closeTime"]).strip():
            if not is_valid_time_hhmm(str(data["closeTime"]).strip()):
                raise ApiError("closeTime must be in HH:MM format", 400)
            restaurant.close_time = str(data["closeTime"]).strip()
        if "operatingDays" in data:
            restaurant.operating_days = ",".join(parse_days(data["operatingDays"]))
        if "imageUrl" in data:
            restaurant.image_url = str(data["imageUrl"]).strip()
        return self.restaurants.save(restaurant)

    def create_menu_item(self, owner: User, data: dict) -> MenuItem:
        restaurant = self.get_owned_restaurant(owner)
        require_fields(data, ["name", "category", "price"])
        name = str(data["name"]).strip()

        duplicate = MenuItem.query.filter_by(restaurant_id=restaurant.id, name=name).first()
        if duplicate:
            raise ApiError("A menu item with this name already exists in your menu", 409)

        price = validate_non_negative_number(data["price"], "price")
        if price <= 0:
            raise ApiError("Price must be greater than zero", 400)

        prep_minutes = (
            validate_positive_int(data["prepMinutes"], "prepMinutes", max_value=180)
            if data.get("prepMinutes") is not None
            else 20
        )

        origin = str(data.get("cuisineOrigin") or restaurant.cuisine_origin or "INDIAN").strip().upper()
        if origin not in {"INDIAN", "INTERNATIONAL"}:
            origin = restaurant.cuisine_origin or "INDIAN"

        tags_raw = data.get("tags", "")
        tags_str = ",".join(t.strip() for t in tags_raw if str(t).strip()) if isinstance(tags_raw, list) else str(tags_raw).strip()

        try:
            schedule_json = validate_schedule_payload(data.get("availabilitySchedule"))
        except ValueError as exc:
            raise ApiError(str(exc), 400) from exc

        item = MenuItem(
            restaurant_id=restaurant.id,
            name=name,
            category=str(data["category"]).strip(),
            cuisine=str(data.get("cuisine") or restaurant.cuisine).strip(),
            cuisine_origin=origin,
            region=str(data.get("region") or restaurant.region).strip(),
            spice_level=str(data.get("spiceLevel") or "Medium").strip(),
            portion_info=str(data.get("portionInfo") or "Serves 1").strip(),
            tags=tags_str,
            is_trending=bool(data.get("isTrending", False)),
            description=str(data.get("description", "")).strip(),
            ingredients=str(data.get("ingredients", "")).strip(),
            price=price,
            image_url=str(data.get("imageUrl", "")).strip(),
            is_veg=bool(data.get("isVeg", False)),
            is_available=bool(data.get("isAvailable", True)),
            availability_schedule=schedule_json,
            prep_minutes=prep_minutes,
        )
        return self.restaurants.save(item)

    def update_menu_item(self, owner: User, item_id: int, data: dict) -> MenuItem:
        restaurant = self.get_owned_restaurant(owner)
        item = self.restaurants.get_menu_item(item_id)
        if not item:
            raise ApiError("Menu item not found", 404)
        if item.restaurant_id != restaurant.id:
            raise ApiError("You cannot modify another restaurant's menu item", 403)

        if "name" in data and str(data["name"]).strip():
            new_name = str(data["name"]).strip()
            duplicate = MenuItem.query.filter(
                MenuItem.restaurant_id == restaurant.id,
                MenuItem.name == new_name,
                MenuItem.id != item.id,
            ).first()
            if duplicate:
                raise ApiError("Another item on your menu already uses this name", 409)
            item.name = new_name
        if "category" in data and str(data["category"]).strip():
            item.category = str(data["category"]).strip()
        if "cuisine" in data and str(data["cuisine"]).strip():
            item.cuisine = str(data["cuisine"]).strip()
        if "region" in data and str(data["region"]).strip():
            item.region = str(data["region"]).strip()
        if "cuisineOrigin" in data and str(data["cuisineOrigin"]).strip().upper() in {"INDIAN", "INTERNATIONAL"}:
            item.cuisine_origin = str(data["cuisineOrigin"]).strip().upper()
        if "spiceLevel" in data and str(data["spiceLevel"]).strip():
            item.spice_level = str(data["spiceLevel"]).strip()
        if "portionInfo" in data:
            item.portion_info = str(data["portionInfo"]).strip()
        if "tags" in data:
            tags_raw = data["tags"]
            item.tags = ",".join(t.strip() for t in tags_raw if str(t).strip()) if isinstance(tags_raw, list) else str(tags_raw).strip()
        if "isTrending" in data:
            item.is_trending = bool(data["isTrending"])
        if "description" in data:
            item.description = str(data["description"]).strip()
        if "ingredients" in data:
            item.ingredients = str(data["ingredients"]).strip()
        if "price" in data:
            price = validate_non_negative_number(data["price"], "price")
            if price <= 0:
                raise ApiError("Price must be greater than zero", 400)
            item.price = price
        if "isVeg" in data:
            item.is_veg = bool(data["isVeg"])
        if "isAvailable" in data:
            item.is_available = bool(data["isAvailable"])
        if "availabilitySchedule" in data:
            try:
                item.availability_schedule = validate_schedule_payload(data["availabilitySchedule"])
            except ValueError as exc:
                raise ApiError(str(exc), 400) from exc
        if "prepMinutes" in data:
            item.prep_minutes = validate_positive_int(
                data["prepMinutes"], "prepMinutes", max_value=180
            )
        if "imageUrl" in data:
            item.image_url = str(data["imageUrl"]).strip()
        return self.restaurants.save(item)

    def delete_menu_item(self, owner: User, item_id: int) -> None:
        restaurant = self.get_owned_restaurant(owner)
        item = self.restaurants.get_menu_item(item_id)
        if not item:
            raise ApiError("Menu item not found", 404)
        if item.restaurant_id != restaurant.id:
            raise ApiError("You cannot delete another restaurant's menu item", 403)
        self.restaurants.delete(item)

    def get_dashboard_stats(self, owner: User) -> dict:
        restaurant = self.get_owned_restaurant(owner)
        orders = self.orders.list_by_restaurant(restaurant.id)

        pending = sum(1 for o in orders if o.status == OrderStatus.PLACED.value)
        accepted = sum(
            1
            for o in orders
            if o.status
            in {
                OrderStatus.ACCEPTED.value,
                OrderStatus.PREPARING.value,
                OrderStatus.READY_FOR_PICKUP.value,
                OrderStatus.PICKED_UP.value,
            }
        )
        completed = sum(1 for o in orders if o.status == OrderStatus.DELIVERED.value)
        rejected = sum(1 for o in orders if o.status == OrderStatus.REJECTED.value)
        total_revenue = round(
            sum(
                float(o.subtotal)
                for o in orders
                if o.status not in {OrderStatus.REJECTED.value, OrderStatus.CANCELLED.value}
            ),
            2,
        )

        status_counts: dict[str, int] = {}
        for status in OrderStatus:
            status_counts[status.value] = sum(1 for o in orders if o.status == status.value)

        return {
            "totalOrders": len(orders),
            "pendingOrders": pending,
            "acceptedOrders": accepted,
            "completedOrders": completed,
            "rejectedOrders": rejected,
            "totalRevenue": total_revenue,
            "menuItemCount": len(restaurant.menu_items),
            "statusBreakdown": [
                {"status": status, "count": count} for status, count in status_counts.items()
            ],
        }
