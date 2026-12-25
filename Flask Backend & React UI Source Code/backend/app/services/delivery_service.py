from app.models import Delivery, DeliveryStatus, Order, OrderStatus, User
from app.models.user import utcnow_iso
from app.repositories import DeliveryRepository, OrderRepository
from app.services.dynamodb_bridge import DuplicateRecordError
from app.services.notification_service import dispatch_order_event
from app.utils import ApiError


class DeliveryService:
    def __init__(self):
        self.deliveries = DeliveryRepository()
        self.orders = OrderRepository()

    def list_available_orders(self) -> list[Order]:
        ready = self.orders.list_ready_for_pickup()
        return [order for order in ready if order.delivery is None]

    def accept_order(self, partner: User, order_id: str) -> Delivery:
        order = self.orders.get_by_id(order_id)
        if not order:
            raise ApiError("Order not found", 404)
        if order.status != OrderStatus.READY_FOR_PICKUP.value:
            raise ApiError("Only orders marked READY_FOR_PICKUP can be accepted", 400)
        if order.delivery is not None:
            raise ApiError("This delivery has already been claimed by another partner", 409)

        delivery = Delivery(
            order_id=order.id,
            partner_id=partner.id,
            partner_name=partner.full_name,
            partner_phone=partner.phone,
            status=DeliveryStatus.ASSIGNED.value,
            pickup_address=order.restaurant.address if order.restaurant else (order.restaurant_address or ""),
            dropoff_address=order.delivery_address,
            partner=partner,
        )
        try:
            saved = self.deliveries.save(delivery)
        except DuplicateRecordError as exc:
            raise ApiError("This delivery has already been claimed by another partner", 409) from exc

        dispatch_order_event(
            DeliveryStatus.ASSIGNED.value,
            order.to_dict(),
            delivery_dict=saved.to_dict(),
        )
        return saved

    def mark_picked_up(self, partner: User, delivery_id: str) -> Delivery:
        delivery = self.deliveries.get_by_id(delivery_id)
        if not delivery:
            raise ApiError("Delivery assignment not found", 404)
        if delivery.partner_id != partner.id:
            raise ApiError("You cannot update another partner's delivery", 403)
        if delivery.status != DeliveryStatus.ASSIGNED.value:
            raise ApiError(f"Cannot mark delivery picked up from status {delivery.status}", 400)

        now_iso = utcnow_iso()
        updated_order = self.orders.update_status(delivery.order_id, OrderStatus.PICKED_UP.value)
        updated_delivery = self.deliveries.update(
            delivery,
            {"status": DeliveryStatus.PICKED_UP.value, "picked_up_at": now_iso},
        )
        updated_delivery.order = updated_order
        dispatch_order_event(
            OrderStatus.PICKED_UP.value,
            updated_order.to_dict(),
            delivery_dict=updated_delivery.to_dict(),
        )
        return updated_delivery

    def mark_delivered(self, partner: User, delivery_id: str) -> Delivery:
        delivery = self.deliveries.get_by_id(delivery_id)
        if not delivery:
            raise ApiError("Delivery assignment not found", 404)
        if delivery.partner_id != partner.id:
            raise ApiError("You cannot update another partner's delivery", 403)
        if delivery.status != DeliveryStatus.PICKED_UP.value:
            raise ApiError("Delivery must be picked up before marking delivered", 400)

        now_iso = utcnow_iso()
        updated_order = self.orders.update_status(delivery.order_id, OrderStatus.DELIVERED.value)
        updated_delivery = self.deliveries.update(
            delivery,
            {
                "status": DeliveryStatus.DELIVERED.value,
                "delivered_at": now_iso,
                "completed_at": now_iso,
            },
        )
        updated_delivery.order = updated_order
        dispatch_order_event(
            OrderStatus.DELIVERED.value,
            updated_order.to_dict(),
            delivery_dict=updated_delivery.to_dict(),
        )
        return updated_delivery

    def get_dashboard_stats(self, partner: User) -> dict:
        assignments = self.deliveries.list_by_partner(partner.id)
        available = self.list_available_orders()
        active = sum(
            1
            for d in assignments
            if d.status in {DeliveryStatus.ASSIGNED.value, DeliveryStatus.PICKED_UP.value}
        )
        completed = sum(1 for d in assignments if d.status == DeliveryStatus.DELIVERED.value)
        earnings = round(completed * 45.0, 2)

        return {
            "availableCount": len(available),
            "activeDeliveries": active,
            "completedDeliveries": completed,
            "estimatedEarnings": earnings,
            "breakdown": [
                {"status": "Available", "count": len(available)},
                {"status": "Active", "count": active},
                {"status": "Completed", "count": completed},
            ],
        }
