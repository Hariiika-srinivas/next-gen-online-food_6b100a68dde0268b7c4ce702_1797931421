from __future__ import annotations

from app.models import MenuItem, Restaurant
from app.repositories.base import BaseRepository


class RestaurantRepository(BaseRepository):
    def _attach_menu(self, restaurant: Restaurant) -> Restaurant:
        raw_items = self.store.list_menu_by_restaurant(restaurant.id)
        menu = [MenuItem.from_item(row, restaurant=restaurant) for row in raw_items]
        menu.sort(key=lambda i: (i.category, i.name))
        restaurant.menu_items = menu
        return restaurant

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
        origin = cuisine_origin.strip().upper()
        reg = region.strip().lower()
        cat = category.strip().lower()
        term = search.strip().lower()
        diet_filter = diet.strip().lower()

        query_origin = origin if origin in {"INDIAN", "INTERNATIONAL"} else None
        raw_restaurants = self.store.list_restaurants(cuisine_origin=query_origin)
        restaurants = [self._attach_menu(Restaurant.from_item(r)) for r in raw_restaurants]

        results: list[Restaurant] = []
        for restaurant in restaurants:
            if reg and reg not in {"all", "all regions"}:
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

        if sort == "price_asc":
            results.sort(key=lambda r: (avg_price(r), r.name))
        elif sort == "price_desc":
            results.sort(key=lambda r: (-avg_price(r), r.name))
        else:
            results.sort(
                key=lambda r: (0 if r.cuisine_origin == "INDIAN" else 1, -float(r.rating), r.name)
            )
        return results

    def list_raw_restaurants(self) -> list[Restaurant]:
        return [Restaurant.from_item(r) for r in self.store.list_restaurants()]

    def get_by_id(self, restaurant_id: str, include_menu: bool = True) -> Restaurant | None:
        item = self.store.get_restaurant(str(restaurant_id))
        if not item:
            return None
        restaurant = Restaurant.from_item(item)
        if include_menu:
            self._attach_menu(restaurant)
        return restaurant

    def get_by_name(self, name: str) -> Restaurant | None:
        target = name.strip().lower()
        for row in self.store.list_restaurants():
            if str(row.get("name", "")).strip().lower() == target:
                return Restaurant.from_item(row)
        return None

    def get_by_owner(self, owner_id: str, include_menu: bool = True) -> Restaurant | None:
        item = self.store.get_restaurant_by_owner(str(owner_id))
        if not item:
            return None
        restaurant = Restaurant.from_item(item)
        if include_menu:
            self._attach_menu(restaurant)
        return restaurant

    def get_menu_item(self, item_id: str) -> MenuItem | None:
        row = self.store.get_menu_item_by_id(str(item_id))
        if not row:
            return None
        restaurant = self.get_by_id(str(row["restaurant_id"]), include_menu=False)
        return MenuItem.from_item(row, restaurant=restaurant)

    def get_menu_by_restaurant(self, restaurant_id: str) -> list[MenuItem]:
        restaurant = self.get_by_id(str(restaurant_id), include_menu=False)
        rows = self.store.list_menu_by_restaurant(str(restaurant_id))
        items = [MenuItem.from_item(row, restaurant=restaurant) for row in rows]
        items.sort(key=lambda i: (i.category, i.name))
        return items

    def list_all_menu_items(self) -> list[MenuItem]:
        rest_map = {r.id: r for r in self.list_raw_restaurants()}
        rows = self.store.list_all_menu_items()
        items = [MenuItem.from_item(row, restaurant=rest_map.get(str(row.get("restaurant_id")))) for row in rows]
        items.sort(key=lambda i: (i.id, i.name))
        return items

    def save(self, entity: Restaurant | MenuItem):
        if isinstance(entity, Restaurant):
            saved = self.store.put_restaurant(entity.to_item())
            return self._attach_menu(Restaurant.from_item(saved))
        saved = self.store.put_menu_item(entity.to_item())
        restaurant = self.get_by_id(str(saved["restaurant_id"]), include_menu=False)
        return MenuItem.from_item(saved, restaurant=restaurant)

    def delete(self, item: MenuItem) -> bool:
        return self.store.delete_menu_item(str(item.restaurant_id), str(item.id))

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
        origin = cuisine_origin.strip().upper()
        term = search.strip().lower()
        cat = category.strip().lower()
        reg = region.strip().lower()
        diet_filter = diet.strip().lower()

        rest_map = {r.id: r for r in self.list_raw_restaurants()}
        if origin in {"INDIAN", "INTERNATIONAL"}:
            raw_items = self.store.list_menu_by_origin(origin)
        else:
            raw_items = self.store.list_all_menu_items()

        filtered: list[MenuItem] = []
        for row in raw_items:
            item = MenuItem.from_item(row, restaurant=rest_map.get(str(row.get("restaurant_id"))))
            if not item.is_available:
                continue
            if origin in {"INDIAN", "INTERNATIONAL"} and item.cuisine_origin != origin:
                continue
            if reg and reg not in {"all", "all regions"} and item.region.lower() != reg:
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
            filtered.sort(
                key=lambda i: (
                    0 if i.cuisine_origin == "INDIAN" else 1,
                    0 if i.is_trending else 1,
                    -(float(i.restaurant.rating) if i.restaurant else 4.5),
                    i.name,
                )
            )
        return filtered
