from flask import Blueprint, jsonify, request

from app.models import UserRole
from app.repositories import OrderRepository
from app.services import OrderService, RestaurantService
from app.utils import current_user, roles_required

restaurant_bp = Blueprint("restaurant", __name__)
restaurant_service = RestaurantService()
order_service = OrderService()
order_repo = OrderRepository()


@restaurant_bp.get("/dashboard")
@roles_required(UserRole.RESTAURANT)
def dashboard():
    owner = current_user()
    restaurant = restaurant_service.get_owned_restaurant(owner)
    stats = restaurant_service.get_dashboard_stats(owner)
    orders = order_repo.list_by_restaurant(restaurant.id)
    return jsonify({
        "restaurant": restaurant.to_dict(include_menu=True),
        "stats": stats,
        "orders": [order.to_dict() for order in orders],
    }), 200


@restaurant_bp.put("/profile")
@roles_required(UserRole.RESTAURANT)
def update_profile():
    data = request.get_json(silent=True) or {}
    restaurant = restaurant_service.update_profile(current_user(), data)
    return jsonify({"restaurant": restaurant.to_dict(include_menu=True)}), 200


@restaurant_bp.get("/menu")
@roles_required(UserRole.RESTAURANT)
def get_menu():
    restaurant = restaurant_service.get_owned_restaurant(current_user())
    return jsonify({"items": [item.to_dict() for item in restaurant.menu_items]}), 200


@restaurant_bp.post("/menu")
@roles_required(UserRole.RESTAURANT)
def add_menu_item():
    data = request.get_json(silent=True) or {}
    item = restaurant_service.create_menu_item(current_user(), data)
    return jsonify({"item": item.to_dict()}), 201


@restaurant_bp.put("/menu/<string:item_id>")
@roles_required(UserRole.RESTAURANT)
def edit_menu_item(item_id: str):
    data = request.get_json(silent=True) or {}
    item = restaurant_service.update_menu_item(current_user(), item_id, data)
    return jsonify({"item": item.to_dict()}), 200


@restaurant_bp.delete("/menu/<string:item_id>")
@roles_required(UserRole.RESTAURANT)
def delete_menu_item(item_id: str):
    restaurant_service.delete_menu_item(current_user(), item_id)
    return jsonify({"message": "Menu item deleted"}), 200


@restaurant_bp.get("/orders")
@roles_required(UserRole.RESTAURANT)
def list_orders():
    restaurant = restaurant_service.get_owned_restaurant(current_user())
    orders = order_repo.list_by_restaurant(restaurant.id)
    return jsonify({"orders": [order.to_dict() for order in orders]}), 200


@restaurant_bp.patch("/orders/<string:order_id>/status")
@roles_required(UserRole.RESTAURANT)
def update_order_status(order_id: str):
    data = request.get_json(silent=True) or {}
    order = order_service.restaurant_update_status(
        current_user(), order_id, str(data.get("status", ""))
    )
    return jsonify({"order": order.to_dict()}), 200
