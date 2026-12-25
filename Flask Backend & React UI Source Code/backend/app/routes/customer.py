from __future__ import annotations

from flask import Blueprint, jsonify, request

from app.models import UserRole
from app.repositories import OrderRepository, RestaurantRepository
from app.utils import ApiError, current_user, roles_required

customer_bp = Blueprint("customer", __name__)
restaurant_repo = RestaurantRepository()
order_repo = OrderRepository()


def _parse_max_price() -> float | None:
    raw = request.args.get("maxPrice")
    if not raw:
        return None
    try:
        val = float(raw)
        return val if val > 0 else None
    except ValueError as exc:
        raise ApiError("maxPrice must be a positive number", 400) from exc


@customer_bp.get("/restaurants")
def list_restaurants():
    restaurants = restaurant_repo.list_all(
        search=request.args.get("search", ""),
        category=request.args.get("category", ""),
        region=request.args.get("region", ""),
        cuisine_origin=request.args.get("cuisineOrigin", ""),
        diet=request.args.get("diet", ""),
        max_price=_parse_max_price(),
        sort=request.args.get("sort", "popularity"),
    )
    return jsonify({"restaurants": [r.to_dict(include_menu=False) for r in restaurants]}), 200


@customer_bp.get("/restaurants/<string:restaurant_id>")
def get_restaurant(restaurant_id: str):
    restaurant = restaurant_repo.get_by_id(restaurant_id)
    if not restaurant:
        raise ApiError("Restaurant not found", 404)
    return jsonify({"restaurant": restaurant.to_dict(include_menu=True)}), 200


@customer_bp.get("/menu-items")
def list_menu_items():
    trending = request.args.get("trending", "").strip().lower() in {"true", "1", "yes"}
    items = restaurant_repo.list_menu_items(
        search=request.args.get("search", ""),
        category=request.args.get("category", ""),
        region=request.args.get("region", ""),
        cuisine_origin=request.args.get("cuisineOrigin", ""),
        diet=request.args.get("diet", ""),
        trending=trending,
        max_price=_parse_max_price(),
        sort=request.args.get("sort", "popularity"),
    )
    return jsonify({"items": [item.to_dict() for item in items]}), 200


@customer_bp.get("/catalog-stats")
def catalog_stats():
    available_items = [i for i in restaurant_repo.list_all_menu_items() if i.is_available]
    restaurants = restaurant_repo.list_raw_restaurants()
    total_dishes = len(available_items)
    indian_dishes = sum(1 for i in available_items if (i.cuisine_origin or "INDIAN").upper() == "INDIAN")
    intl_dishes = total_dishes - indian_dishes
    indian_pct = round((indian_dishes / total_dishes) * 100, 1) if total_dishes else 0
    intl_pct = round((intl_dishes / total_dishes) * 100, 1) if total_dishes else 0
    total_rest = len(restaurants)
    indian_rest = sum(1 for r in restaurants if (r.cuisine_origin or "INDIAN").upper() == "INDIAN")
    intl_rest = total_rest - indian_rest

    region_map: dict[str, dict] = {}
    for item in available_items:
        origin = "INTERNATIONAL" if (item.cuisine_origin or "INDIAN").upper() == "INTERNATIONAL" else "INDIAN"
        region = item.region or "Other"
        if region in region_map:
            region_map[region]["count"] += 1
        else:
            region_map[region] = {"region": region, "count": 1, "origin": origin}

    regions = sorted(
        region_map.values(),
        key=lambda r: (0 if r["origin"] == "INDIAN" else 1, -r["count"]),
    )

    return jsonify({
        "totalDishes": total_dishes,
        "indianDishes": indian_dishes,
        "internationalDishes": intl_dishes,
        "indianPercentage": indian_pct,
        "internationalPercentage": intl_pct,
        "totalRestaurants": total_rest,
        "indianRestaurants": indian_rest,
        "internationalRestaurants": intl_rest,
        "regions": regions,
    }), 200


@customer_bp.get("/catalog-validation")
def catalog_validation():
    from app.services.catalog_validator import validate_catalog

    items = [item.to_dict() for item in restaurant_repo.list_all_menu_items()]
    return jsonify(validate_catalog(items)), 200


@customer_bp.get("/orders")
@roles_required(UserRole.CUSTOMER)
def list_my_orders():
    user = current_user()
    orders = order_repo.list_by_customer(user.id)
    return jsonify({"orders": [order.to_dict() for order in orders]}), 200
