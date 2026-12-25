from enum import Enum

from app.extensions import db
from app.models.user import utcnow


class OrderStatus(str, Enum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    READY_FOR_PICKUP = "READY_FOR_PICKUP"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(32), unique=True, nullable=False, index=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    restaurant_id = db.Column(
        db.Integer,
        db.ForeignKey("restaurants.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status = db.Column(db.String(32), nullable=False, default=OrderStatus.PLACED.value, index=True)
    payment_method = db.Column(db.String(32), nullable=False, default="COD")
    delivery_address = db.Column(db.String(300), nullable=False)
    contact_phone = db.Column(db.String(40), nullable=False)
    notes = db.Column(db.String(300), nullable=False, default="")

    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    delivery_fee = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    tax = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    total = db.Column(db.Numeric(10, 2), nullable=False)

    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    customer = db.relationship("User", foreign_keys=[customer_id], back_populates="orders")
    restaurant = db.relationship("Restaurant", back_populates="orders")
    items = db.relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan", lazy="select"
    )
    delivery = db.relationship(
        "Delivery", back_populates="order", uselist=False, cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "orderNumber": self.order_number,
            "customerId": self.customer_id,
            "customerName": self.customer.full_name if self.customer else None,
            "restaurantId": self.restaurant_id,
            "restaurantName": self.restaurant.name if self.restaurant else None,
            "restaurantAddress": self.restaurant.address if self.restaurant else None,
            "status": self.status,
            "paymentMethod": self.payment_method,
            "deliveryAddress": self.delivery_address,
            "contactPhone": self.contact_phone,
            "notes": self.notes,
            "subtotal": float(self.subtotal),
            "deliveryFee": float(self.delivery_fee),
            "tax": float(self.tax),
            "total": float(self.total),
            "items": [item.to_dict() for item in self.items],
            "delivery": self.delivery.to_dict() if self.delivery else None,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }
