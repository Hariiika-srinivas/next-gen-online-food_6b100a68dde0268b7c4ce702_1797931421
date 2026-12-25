from sqlalchemy.orm import joinedload, selectinload

from app.extensions import db
from app.models import MenuItem, Restaurant
from app.repositories.base import BaseRepository


class RestaurantRepository(BaseRepository):
    def list_all(
        self,
        search: str = "",
        category: str = "",
        region: str = "",
        cuisine_origin: str = "",
        diet: str = "",
        max_price: float | None = None,
        sort: str = "popularity",
    ) -> list[Restaurant]:
        restaurants = Restaurant.query.options(selectinload(Restaurant.menu_items)).all()
        results: list[Restaurant] = []
        term = search.strip().lower()
        cat = category.strip().lower()
        reg = region.strip().lower()
        origin = cuisine_origin.strip().upper()
        diet_filter = diet.strip().lower()

        for restaurant in restaurants:
            if origin in {"INDIAN", "INTERNATIONAL"} and restaurant.cuisine_origin != origin:
                continue
            if reg and reg != "all":
                rest_reg = restaurant.region.lower()
                item_reg_hit = any(i.region.lower() == reg for i in restaurant.menu_items)
                if rest_reg != reg and not item_reg_hit:
                    continue

            matching_items = list(restaurant.menu_items)
            if cat and cat != "all":
                matching_items = [
                    item
                    for item in matching_items
                    if cat in item.category.lower()
                    or cat in (item.tags or "").lower()
                    or cat in restaurant.cuisine.lower()
                ]
            if diet_filter == "veg":
                matching_items = [item for item in matching_items if item.is_veg]
            elif diet_filter in {"non_veg", "non-veg", "nonveg"}:
                matching_items = [item for item in matching_items if not item.is_veg]
            if max_price is not None:
                matching_items = [
                    item for item in matching_items if float(item.price) <= max_price
                ]
            if term:
                rest_match = (
                    term in restaurant.name.lower()
                    or term in restaurant.cuisine.lower()
                    or term in restaurant.region.lower()
                    or term in restaurant.country_or_state.lower()
                    or term in restaurant.description.lower()
                )
                item_match = any(
                    term in item.name.lower()
                    or term in item.category.lower()
                    or term in item.region.lower()
                    or term in item.cuisine.lower()
                    or term in (item.tags or "").lower()
                    or term in item.description.lower()
                    or term in (item.ingredients or "").lower()
                    for item in restaurant.menu_items
                )
                if not rest_match and not item_match:
                    continue
            if (cat and cat != "all") or diet_filter in {"veg", "non_veg", "non-veg", "nonveg"} or max_price is not None:
                if not matching_items:
                    continue
            results.append(restaurant)

        def avg_price(r: Restaurant) -> float:
            prices = [float(i.price) for i in r.menu_items]
            return sum(prices) / len(prices) if prices else 0.0

        if sort == "rating":
            results.sort(key=lambda r: (0 if r.cuisine_origin == "INDIAN" else 1, -float(r.rating), r.name))
        elif sort == "price_asc":
            results.sort(key=lambda r: (avg_price(r), r.name))
        elif sort == "price_desc":
            results.sort(key=lambda r: (-avg_price(r), r.name))
        else:
            # Default: Indian-first popularity ordering
            results.sort(key=lambda r: (0 if r.cuisine_origin == "INDIAN" else 1, -float(r.rating), r.name))
        return results

    def get_by_id(self, restaurant_id: int) -> Restaurant | None:
        return (
            Restaurant.query.options(selectinload(Restaurant.menu_items))
            .filter_by(id=restaurant_id)
            .first()
        )

    def get_by_owner(self, owner_id: int) -> Restaurant | None:
        return Restaurant.query.filter_by(owner_id=owner_id).first()

    def get_menu_item(self, item_id: int) -> MenuItem | None:
        return db.session.get(MenuItem, item_id)

    def list_menu_items(
        self,
        search: str = "",
        category: str = "",
        region: str = "",
        cuisine_origin: str = "",
        diet: str = "",
        trending: bool = False,
        max_price: float | None = None,
        sort: str = "popularity",
    ) -> list[MenuItem]:
        items = (
            MenuItem.query.options(joinedload(MenuItem.restaurant))
            .filter_by(is_available=True)
            .all()
        )
        term = search.strip().lower()
        cat = category.strip().lower()
        reg = region.strip().lower()
        origin = cuisine_origin.strip().upper()
        diet_filter = diet.strip().lower()

        filtered: list[MenuItem] = []
        for item in items:
            if origin in {"INDIAN", "INTERNATIONAL"} and item.cuisine_origin != origin:
                continue
            if reg and reg != "all" and item.region.lower() != reg:
                continue
            if cat and cat != "all":
                if cat not in item.category.lower() and cat not in (item.tags or "").lower():
                    continue
            if diet_filter == "veg" and not item.is_veg:
                continue
            if diet_filter in {"non_veg", "non-veg", "nonveg"} and item.is_veg:
                continue
            if trending and not item.is_trending:
                continue
            if max_price is not None and float(item.price) > max_price:
                continue
            if term:
                rest_name = item.restaurant.name.lower() if item.restaurant else ""
                if (
                    term not in item.name.lower()
                    and term not in item.description.lower()
                    and term not in (item.ingredients or "").lower()
                    and term not in item.category.lower()
                    and term not in item.cuisine.lower()
                    and term not in item.region.lower()
                    and term not in (item.tags or "").lower()
                    and term not in rest_name
                ):
                    continue
            filtered.append(item)

        if sort == "price_asc":
            filtered.sort(key=lambda i: (float(i.price), i.name))
        elif sort == "price_desc":
            filtered.sort(key=lambda i: (-float(i.price), i.name))
        elif sort == "rating":
            filtered.sort(
                key=lambda i: (
                    0 if i.cuisine_origin == "INDIAN" else 1,
                    -(float(i.restaurant.rating) if i.restaurant else 4.5),
                    i.name,
                )
            )
        else:
            # Default: Indian first, trending first, then restaurant rating
            filtered.sort(
                key=lambda i: (
                    0 if i.cuisine_origin == "INDIAN" else 1,
                    0 if i.is_trending else 1,
                    -(float(i.restaurant.rating) if i.restaurant else 4.5),
                    i.name,
                )
            )
        return filtered
