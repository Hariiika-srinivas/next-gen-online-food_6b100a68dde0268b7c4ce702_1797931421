from app.extensions import db
from app.models import Order
from app.repositories.base import BaseRepository


class OrderRepository(BaseRepository):
    def get_by_id(self, order_id: int) -> Order | None:
        return db.session.get(Order, order_id)

    def list_by_customer(self, customer_id: int) -> list[Order]:
        return (
            Order.query.filter_by(customer_id=customer_id)
            .order_by(Order.created_at.desc())
            .all()
        )

    def list_by_restaurant(self, restaurant_id: int) -> list[Order]:
        return (
            Order.query.filter_by(restaurant_id=restaurant_id)
            .order_by(Order.created_at.desc())
            .all()
        )

    def list_ready_for_pickup(self) -> list[Order]:
        return (
            Order.query.filter_by(status="READY_FOR_PICKUP")
            .order_by(Order.updated_at.asc())
            .all()
        )
