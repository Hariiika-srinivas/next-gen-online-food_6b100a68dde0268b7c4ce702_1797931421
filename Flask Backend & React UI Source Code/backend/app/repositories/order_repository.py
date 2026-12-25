from __future__ import annotations

from app.models import Delivery, Order, Restaurant, User
from app.repositories.base import BaseRepository


class OrderRepository(BaseRepository):
    def _hydrate(self, row: dict) -> Order:
        oid = str(row.get("order_id") or "")
        customer_raw = self.store.get_user(str(row.get("customer_id") or "")) if row.get("customer_id") else None
        restaurant_raw = self.store.get_restaurant(str(row.get("restaurant_id") or "")) if row.get("restaurant_id") else None
        delivery_raw = self.store.get_delivery_by_order(oid) if oid else None

        customer = User.from_item(customer_raw) if customer_raw else None
        restaurant = Restaurant.from_item(restaurant_raw) if restaurant_raw else None
        delivery = None
        if delivery_raw:
            partner_raw = (
                self.store.get_user(str(delivery_raw.get("partner_id") or ""))
                if delivery_raw.get("partner_id")
                else None
            )
            partner = User.from_item(partner_raw) if partner_raw else None
            delivery = Delivery.from_item(delivery_raw, partner=partner)

        return Order.from_item(
            row,
            customer=customer,
            restaurant=restaurant,
            delivery=delivery,
        )

    def get_by_id(self, order_id: str) -> Order | None:
        row = self.store.get_order(str(order_id))
        return self._hydrate(row) if row else None

    def list_by_customer(self, customer_id: str) -> list[Order]:
        rows = self.store.list_orders_by_customer(str(customer_id))
        orders = [self._hydrate(row) for row in rows]
        orders.sort(key=lambda o: o.created_at or "", reverse=True)
        return orders

    def list_by_restaurant(self, restaurant_id: str) -> list[Order]:
        rows = self.store.list_orders_by_restaurant(str(restaurant_id))
        orders = [self._hydrate(row) for row in rows]
        orders.sort(key=lambda o: o.created_at or "", reverse=True)
        return orders

    def list_ready_for_pickup(self) -> list[Order]:
        rows = self.store.list_orders_by_status("READY_FOR_PICKUP")
        orders = [self._hydrate(row) for row in rows]
        orders.sort(key=lambda o: o.updated_at or "")
        return orders

    def save(self, order: Order) -> Order:
        saved = self.store.put_order(order.to_item())
        return self._hydrate(saved)

    def update_status(self, order_id: str, status: str) -> Order:
        saved = self.store.update_order_status(str(order_id), status)
        return self._hydrate(saved)
