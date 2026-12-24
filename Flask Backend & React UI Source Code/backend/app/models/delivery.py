from enum import Enum

from app.extensions import db
from app.models.user import utcnow


class DeliveryStatus(str, Enum):
    ASSIGNED = "ASSIGNED"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"


class Delivery(db.Model):
    __tablename__ = "deliveries"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    partner_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status = db.Column(db.String(32), nullable=False, default=DeliveryStatus.ASSIGNED.value)
    pickup_address = db.Column(db.String(300), nullable=False)
    dropoff_address = db.Column(db.String(300), nullable=False)
    assigned_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    picked_up_at = db.Column(db.DateTime(timezone=True), nullable=True)
    delivered_at = db.Column(db.DateTime(timezone=True), nullable=True)

    order = db.relationship("Order", back_populates="delivery")
    partner = db.relationship("User", back_populates="deliveries")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "orderId": self.order_id,
            "partnerId": self.partner_id,
            "partnerName": self.partner.full_name if self.partner else None,
            "partnerPhone": self.partner.phone if self.partner else None,
            "status": self.status,
            "pickupAddress": self.pickup_address,
            "dropoffAddress": self.dropoff_address,
            "assignedAt": self.assigned_at.isoformat() if self.assigned_at else None,
            "pickedUpAt": self.picked_up_at.isoformat() if self.picked_up_at else None,
            "deliveredAt": self.delivered_at.isoformat() if self.delivered_at else None,
        }
