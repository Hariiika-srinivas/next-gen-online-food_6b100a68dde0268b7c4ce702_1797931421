from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.models import UserRole
from app.services import OrderService
from app.utils import current_user, roles_required

orders_bp = Blueprint("orders", __name__)
order_service = OrderService()


@orders_bp.post("")
@roles_required(UserRole.CUSTOMER)
def create_order():
    data = request.get_json(silent=True) or {}
    order = order_service.create_order(current_user(), data)
    return jsonify({"order": order.to_dict()}), 201


@orders_bp.post("/validate-cart")
def validate_cart():
    data = request.get_json(silent=True) or {}
    return jsonify(order_service.validate_cart(data)), 200


@orders_bp.get("/<int:order_id>")
@jwt_required()
def get_order(order_id: int):
    order = order_service.get_order_authorized(current_user(), order_id)
    return jsonify({"order": order.to_dict()}), 200
