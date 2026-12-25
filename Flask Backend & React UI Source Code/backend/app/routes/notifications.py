from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.models import UserRole
from app.repositories import NotificationRepository, RestaurantRepository
from app.services.notification_service import get_notification_mode
from app.utils import current_user

notifications_bp = Blueprint("notifications", __name__)
notification_repo = NotificationRepository()
restaurant_repo = RestaurantRepository()


@notifications_bp.get("")
@jwt_required()
def list_my_notifications():
    """Return notifications scoped strictly to the authenticated user's role and ownership."""
    user = current_user()
    rows = notification_repo.list_by_role(user.role, limit=100)

    if user.role == UserRole.CUSTOMER.value:
        rows = [n for n in rows if str(n.recipient_id) == str(user.id)]
    elif user.role == UserRole.RESTAURANT.value:
        restaurant = restaurant_repo.get_by_owner(user.id, include_menu=False)
        if not restaurant:
            return jsonify({"notifications": [], "mode": get_notification_mode()}), 200
        rows = [n for n in rows if str(n.recipient_id) == str(restaurant.id)]
    elif user.role == UserRole.DELIVERY_PARTNER.value:
        rows = [
            n
            for n in rows
            if n.recipient_id is None or str(n.recipient_id) == str(user.id)
        ]

    mode = get_notification_mode()
    return jsonify({
        "notifications": [n.to_dict() for n in rows[:50]],
        "mode": mode,
        "simulated": mode != "sns",
    }), 200
