from app.extensions import db
from app.models import Delivery, DeliveryStatus, Order, OrderStatus, User
from app.models.user import utcnow
from app.repositories import DeliveryRepository, OrderRepository
from app.services.notification_service import dispatch_order_event
from app.utils import ApiError


class DeliveryService:
    def __init__(self):
        self.deliveries = DeliveryRepository()
        self.orders = OrderRepository()

    def list_available_orders(self) -> list[Order]:
        ready = self.orders.list_ready_for_pickup()
        return [order for order in ready if order.delivery is None]

    def accept_order(self, partner: User, order_id: int) -> Delivery:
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
            status=DeliveryStatus.ASSIGNED.value,
            pickup_address=order.restaurant.address if order.restaurant else "",
            dropoff_address=order.delivery_address,
        )
        saved = self.deliveries.save(delivery)
        dispatch_order_event(
            DeliveryStatus.ASSIGNED.value,
            order.to_dict(),
            delivery_dict=saved.to_dict(),
        )
        return saved

    def mark_picked_up(self, partner: User, delivery_id: int) -> Delivery:
        delivery = self.deliveries.get_by_id(delivery_id)
        if not delivery:
            raise ApiError("Delivery assignment not found", 404)
        if delivery.partner_id != partner.id:
            raise ApiError("You cannot update another partner's delivery", 403)
        if delivery.status != DeliveryStatus.ASSIGNED.value:
            raise ApiError(f"Cannot mark delivery picked up from status {delivery.status}", 400)

        delivery.status = DeliveryStatus.PICKED_UP.value
        delivery.picked_up_at = utcnow()
        delivery.order.status = OrderStatus.PICKED_UP.value
        db.session.commit()
        dispatch_order_event(
            OrderStatus.PICKED_UP.value,
            delivery.order.to_dict(),
            delivery_dict=delivery.to_dict(),
        )
        return delivery

    def mark_delivered(self, partner: User, delivery_id: int) -> Delivery:
        delivery = self.deliveries.get_by_id(delivery_id)
        if not delivery:
            raise ApiError("Delivery assignment not found", 404)
        if delivery.partner_id != partner.id:
            raise ApiError("You cannot update another partner's delivery", 403)
        if delivery.status != DeliveryStatus.PICKED_UP.value:
            raise ApiError("Delivery must be picked up before marking delivered", 400)

        delivery.status = DeliveryStatus.DELIVERED.value
        delivery.delivered_at = utcnow()
        delivery.order.status = OrderStatus.DELIVERED.value
        db.session.commit()
        dispatch_order_event(
            OrderStatus.DELIVERED.value,
            delivery.order.to_dict(),
            delivery_dict=delivery.to_dict(),
        )
        return delivery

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
