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


@orders_bp.post("/<int:order_id>/cancel")
@roles_required(UserRole.CUSTOMER)
def cancel_order(order_id: int):
    order = order_service.customer_cancel_order(current_user(), order_id)
    return jsonify({"order": order.to_dict()}), 200


@orders_bp.get("/<int:order_id>/notifications")
@jwt_required()
def get_order_notifications(order_id: int):
    from app.models import Notification
    from app.services.notification_service import get_notification_mode

    order = order_service.get_order_authorized(current_user(), order_id)
    rows = (
        Notification.query.filter_by(order_id=order.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    mode = get_notification_mode()
    return jsonify({
        "notifications": [n.to_dict() for n in rows],
        "mode": mode,
        "simulated": mode != "sns",
    }), 200
