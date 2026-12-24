from app.extensions import db
from app.models import Delivery
from app.repositories.base import BaseRepository


class DeliveryRepository(BaseRepository):
    def get_by_id(self, delivery_id: int) -> Delivery | None:
        return db.session.get(Delivery, delivery_id)

    def get_by_order_id(self, order_id: int) -> Delivery | None:
        return Delivery.query.filter_by(order_id=order_id).first()

    def list_by_partner(self, partner_id: int) -> list[Delivery]:
        return (
            Delivery.query.filter_by(partner_id=partner_id)
            .order_by(Delivery.assigned_at.desc())
            .all()
        )
