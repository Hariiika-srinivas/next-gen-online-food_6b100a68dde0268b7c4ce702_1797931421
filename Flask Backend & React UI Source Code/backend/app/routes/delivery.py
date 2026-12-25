from flask import Blueprint, jsonify

from app.models import UserRole
from app.repositories import DeliveryRepository
from app.services import DeliveryService
from app.utils import current_user, roles_required

delivery_bp = Blueprint("delivery", __name__)
delivery_service = DeliveryService()
delivery_repo = DeliveryRepository()


@delivery_bp.get("/dashboard")
@roles_required(UserRole.DELIVERY_PARTNER)
def dashboard():
    partner = current_user()
    stats = delivery_service.get_dashboard_stats(partner)
    available = delivery_service.list_available_orders()
    assignments = delivery_repo.list_by_partner(partner.id)
    return jsonify({
        "stats": stats,
        "availableOrders": [order.to_dict() for order in available],
        "assignments": [
            {**delivery.to_dict(), "order": delivery.order.to_dict()}
            for delivery in assignments
            if delivery.order is not None
        ],
    }), 200


@delivery_bp.get("/available")
@roles_required(UserRole.DELIVERY_PARTNER)
def list_available():
    orders = delivery_service.list_available_orders()
    return jsonify({"orders": [order.to_dict() for order in orders]}), 200


@delivery_bp.post("/orders/<string:order_id>/accept")
@roles_required(UserRole.DELIVERY_PARTNER)
def accept_order(order_id: str):
    delivery = delivery_service.accept_order(current_user(), order_id)
    return jsonify({
        "delivery": delivery.to_dict(),
        "order": delivery.order.to_dict() if delivery.order else None,
    }), 201


@delivery_bp.patch("/assignments/<string:delivery_id>/pickup")
@roles_required(UserRole.DELIVERY_PARTNER)
def mark_picked_up(delivery_id: str):
    delivery = delivery_service.mark_picked_up(current_user(), delivery_id)
    return jsonify({
        "delivery": delivery.to_dict(),
        "order": delivery.order.to_dict() if delivery.order else None,
    }), 200


@delivery_bp.patch("/assignments/<string:delivery_id>/deliver")
@roles_required(UserRole.DELIVERY_PARTNER)
def mark_delivered(delivery_id: str):
    delivery = delivery_service.mark_delivered(current_user(), delivery_id)
    return jsonify({
        "delivery": delivery.to_dict(),
        "order": delivery.order.to_dict() if delivery.order else None,
    }), 200
