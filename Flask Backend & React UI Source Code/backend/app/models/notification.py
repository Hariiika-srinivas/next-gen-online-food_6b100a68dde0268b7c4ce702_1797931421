from app.extensions import db
from app.models.user import utcnow


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    notification_id = db.Column(db.String(48), unique=True, nullable=False, index=True)
    order_id = db.Column(
        db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    order_number = db.Column(db.String(32), nullable=False, index=True)
    event_type = db.Column(db.String(48), nullable=False, index=True)
    recipient_role = db.Column(db.String(32), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, nullable=True, index=True)
    subject = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)
    channel = db.Column(db.String(24), nullable=False, default="LOCAL_MOCK")
    simulated = db.Column(db.Boolean, nullable=False, default=True)
    delivery_status = db.Column(db.String(32), nullable=False, default="RECORDED_LOCALLY")
    message_id = db.Column(db.String(120), nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "notificationId": self.notification_id,
            "orderId": self.order_id,
            "orderNumber": self.order_number,
            "eventType": self.event_type,
            "recipientRole": self.recipient_role,
            "recipientId": self.recipient_id,
            "subject": self.subject,
            "message": self.message,
            "channel": self.channel,
            "simulated": bool(self.simulated),
            "deliveryStatus": self.delivery_status,
            "messageId": self.message_id,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }
