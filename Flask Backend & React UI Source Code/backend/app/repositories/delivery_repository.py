from __future__ import annotations

from app.models import Delivery, Order, Restaurant, User
from app.repositories.base import BaseRepository


class DeliveryRepository(BaseRepository):
    def _hydrate(self, row: dict) -> Delivery:
        partner_raw = self.store.get_user(str(row.get("partner_id") or "")) if row.get("partner_id") else None
        partner = User.from_item(partner_raw) if partner_raw else None

        order_raw = self.store.get_order(str(row.get("order_id") or "")) if row.get("order_id") else None
        order = None
        if order_raw:
            cust_raw = (
                self.store.get_user(str(order_raw.get("customer_id") or ""))
                if order_raw.get("customer_id")
                else None
            )
            rest_raw = (
                self.store.get_restaurant(str(order_raw.get("restaurant_id") or ""))
                if order_raw.get("restaurant_id")
                else None
            )
            order = Order.from_item(
                order_raw,
                customer=User.from_item(cust_raw) if cust_raw else None,
                restaurant=Restaurant.from_item(rest_raw) if rest_raw else None,
            )

        delivery = Delivery.from_item(row, order=order, partner=partner)
        if order is not None:
            order.delivery = Delivery.from_item(row, partner=partner)
        return delivery

    def get_by_id(self, delivery_id: str) -> Delivery | None:
        row = self.store.get_delivery(str(delivery_id))
        return self._hydrate(row) if row else None

    def get_by_order_id(self, order_id: str) -> Delivery | None:
        row = self.store.get_delivery_by_order(str(order_id))
        return self._hydrate(row) if row else None

    def list_by_partner(self, partner_id: str) -> list[Delivery]:
        rows = self.store.list_deliveries_by_partner(str(partner_id))
        deliveries = [self._hydrate(row) for row in rows]
        deliveries.sort(key=lambda d: d.assigned_at or "", reverse=True)
        return deliveries

    def save(self, delivery: Delivery) -> Delivery:
        saved = self.store.put_delivery(delivery.to_item())
        return self._hydrate(saved)

    def update(self, delivery: Delivery, updates: dict) -> Delivery:
        saved = self.store.update_delivery(str(delivery.id), updates)
        return self._hydrate(saved)
