from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.models import UserRole
from app.repositories import NotificationRepository
from app.services import OrderService
from app.services.notification_service import get_notification_mode
from app.utils import current_user, roles_required

orders_bp = Blueprint("orders", __name__)
order_service = OrderService()
notification_repo = NotificationRepository()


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


@orders_bp.get("/<string:order_id>")
@jwt_required()
def get_order(order_id: str):
    order = order_service.get_order_authorized(current_user(), order_id)
    return jsonify({"order": order.to_dict()}), 200


@orders_bp.post("/<string:order_id>/cancel")
@roles_required(UserRole.CUSTOMER)
def cancel_order(order_id: str):
    order = order_service.customer_cancel_order(current_user(), order_id)
    return jsonify({"order": order.to_dict()}), 200


@orders_bp.get("/<string:order_id>/notifications")
@jwt_required()
def get_order_notifications(order_id: str):
    order = order_service.get_order_authorized(current_user(), order_id)
    rows = notification_repo.list_by_order(order.id)
    mode = get_notification_mode()
    return jsonify({
        "notifications": [n.to_dict() for n in rows],
        "mode": mode,
        "simulated": mode != "sns",
    }), 200
