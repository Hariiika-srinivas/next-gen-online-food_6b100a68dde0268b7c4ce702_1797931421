from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.models import Notification, Restaurant, UserRole
from app.services.notification_service import get_notification_mode
from app.utils import current_user

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.get("")
@jwt_required()
def list_my_notifications():
    """Return notifications scoped strictly to the authenticated user's role and ownership."""
    user = current_user()
    query = Notification.query.filter_by(recipient_role=user.role)

    if user.role == UserRole.CUSTOMER.value:
        query = query.filter_by(recipient_id=user.id)
    elif user.role == UserRole.RESTAURANT.value:
        restaurant = Restaurant.query.filter_by(owner_id=user.id).first()
        if not restaurant:
            return jsonify({"notifications": [], "mode": get_notification_mode()}), 200
        query = query.filter_by(recipient_id=restaurant.id)
    elif user.role == UserRole.DELIVERY_PARTNER.value:
        query = query.filter(
            (Notification.recipient_id == user.id) | (Notification.recipient_id.is_(None))
        )

    rows = query.order_by(Notification.created_at.desc()).limit(50).all()
    mode = get_notification_mode()
    return jsonify({
        "notifications": [n.to_dict() for n in rows],
        "mode": mode,
        "simulated": mode != "sns",
    }), 200
