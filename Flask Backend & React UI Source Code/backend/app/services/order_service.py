from decimal import Decimal
import uuid

from app.models import Order, OrderItem, OrderStatus, User, UserRole
from app.repositories import OrderRepository, RestaurantRepository
from app.services.notification_service import dispatch_order_event
from app.utils import ApiError, require_fields, validate_entity_id, validate_positive_int
from app.utils.availability import evaluate_dish_availability

DELIVERY_FEE = Decimal("39.00")
FREE_DELIVERY_THRESHOLD = Decimal("399.00")
TAX_RATE = Decimal("0.05")

RESTAURANT_TRANSITIONS: dict[str, set[str]] = {
    OrderStatus.PLACED.value: {OrderStatus.ACCEPTED.value, OrderStatus.REJECTED.value},
    OrderStatus.ACCEPTED.value: {OrderStatus.PREPARING.value, OrderStatus.READY_FOR_PICKUP.value},
    OrderStatus.PREPARING.value: {OrderStatus.READY_FOR_PICKUP.value},
}


class OrderService:
    def __init__(self):
        self.orders = OrderRepository()
        self.restaurants = RestaurantRepository()

    def create_order(self, customer: User, data: dict) -> Order:
        require_fields(data, ["restaurantId", "items", "deliveryAddress", "contactPhone"])
        restaurant_id = validate_entity_id(data["restaurantId"], "restaurantId")
        restaurant = self.restaurants.get_by_id(restaurant_id)
        if not restaurant:
            raise ApiError("Selected restaurant was not found", 404)
        if not restaurant.is_open:
            raise ApiError("This restaurant is currently closed for orders", 400)

        raw_items = data.get("items")
        if not isinstance(raw_items, list) or len(raw_items) == 0:
            raise ApiError("Order must include at least one menu item", 400)

        subtotal = Decimal("0.00")
        order_items: list[OrderItem] = []

        for entry in raw_items:
            if not isinstance(entry, dict):
                raise ApiError("Each cart item must be an object", 400)
            menu_item_id = validate_entity_id(entry.get("menuItemId"), "menuItemId")
            quantity = validate_positive_int(entry.get("quantity"), "quantity", max_value=25)
            menu_item = self.restaurants.get_menu_item(menu_item_id)
            if not menu_item or menu_item.restaurant_id != restaurant.id:
                raise ApiError("One or more items do not belong to the selected restaurant", 400)
            avail = evaluate_dish_availability(
                item_is_available=bool(menu_item.is_available),
                item_schedule=menu_item.availability_schedule,
                restaurant_is_open=bool(restaurant.is_open),
                restaurant_timezone=restaurant.timezone,
                restaurant_open_time=restaurant.open_time,
                restaurant_close_time=restaurant.close_time,
                restaurant_operating_days=restaurant.operating_days,
            )
            if not avail["isAvailableNow"]:
                raise ApiError(f"'{menu_item.name}' is not available right now ({avail['label']})", 400)

            unit_price = Decimal(str(menu_item.price)).quantize(Decimal("0.01"))
            line_total = (unit_price * quantity).quantize(Decimal("0.01"))
            subtotal += line_total

            order_items.append(
                OrderItem(
                    menu_item_id=menu_item.id,
                    item_name=menu_item.name,
                    unit_price=float(unit_price),
                    quantity=quantity,
                    line_total=float(line_total),
                    image_url=menu_item.image_url,
                )
            )

        delivery_fee = Decimal("0.00") if subtotal >= FREE_DELIVERY_THRESHOLD else DELIVERY_FEE
        tax = (subtotal * TAX_RATE).quantize(Decimal("0.01"))
        total = (subtotal + delivery_fee + tax).quantize(Decimal("0.01"))

        payment_method = str(data.get("paymentMethod", "COD")).strip().upper()
        if payment_method not in {"COD", "DEMO_CARD"}:
            raise ApiError("Invalid payment method. Choose COD or DEMO_CARD", 400)

        order = Order(
            order_number=f"ORD-{uuid.uuid4().hex[:6].upper()}",
            customer_id=customer.id,
            customer_name=customer.full_name,
            restaurant_id=restaurant.id,
            restaurant_name=restaurant.name,
            restaurant_address=restaurant.address,
            status=OrderStatus.PLACED.value,
            payment_method=payment_method,
            delivery_address=str(data["deliveryAddress"]).strip(),
            contact_phone=str(data["contactPhone"]).strip(),
            notes=str(data.get("notes", "")).strip()[:300],
            subtotal=float(subtotal),
            delivery_fee=float(delivery_fee),
            tax=float(tax),
            total=float(total),
            items=order_items,
            customer=customer,
            restaurant=restaurant,
        )
        saved = self.orders.save(order)
        dispatch_order_event(OrderStatus.PLACED.value, saved.to_dict())
        return saved

    def validate_cart(self, data: dict) -> dict:
        restaurant_id = validate_entity_id(data.get("restaurantId"), "restaurantId")
        restaurant = self.restaurants.get_by_id(restaurant_id)
        if not restaurant:
            raise ApiError("Selected restaurant was not found", 404)
        raw_items = data.get("items") or []
        if not isinstance(raw_items, list):
            raise ApiError("items must be an array", 400)
        issues: list[dict] = []
        results: list[dict] = []
        for entry in raw_items:
            if not isinstance(entry, dict):
                continue
            menu_item_id = validate_entity_id(entry.get("menuItemId"), "menuItemId")
            menu_item = self.restaurants.get_menu_item(menu_item_id)
            if not menu_item or menu_item.restaurant_id != restaurant.id:
                issue = {"menuItemId": menu_item_id, "name": "Unknown dish", "reason": "Not found in this restaurant"}
                issues.append(issue)
                continue
            avail = evaluate_dish_availability(
                item_is_available=bool(menu_item.is_available),
                item_schedule=menu_item.availability_schedule,
                restaurant_is_open=bool(restaurant.is_open),
                restaurant_timezone=restaurant.timezone,
                restaurant_open_time=restaurant.open_time,
                restaurant_close_time=restaurant.close_time,
                restaurant_operating_days=restaurant.operating_days,
            )
            results.append({"menuItemId": menu_item.id, "name": menu_item.name, "availability": avail})
            if not avail["isAvailableNow"]:
                issues.append({
                    "menuItemId": menu_item.id,
                    "name": menu_item.name,
                    "label": avail["label"],
                    "reason": avail["reason"],
                })
        return {"valid": len(issues) == 0, "issues": issues, "items": results}

    def get_order_authorized(self, user: User, order_id: str) -> Order:
        order = self.orders.get_by_id(order_id)
        if not order:
            raise ApiError("Order not found", 404)

        if user.role == UserRole.CUSTOMER.value and order.customer_id == user.id:
            return order
        if user.role == UserRole.RESTAURANT.value:
            restaurant = self.restaurants.get_by_owner(user.id, include_menu=False)
            if restaurant and order.restaurant_id == restaurant.id:
                return order
        if user.role == UserRole.DELIVERY_PARTNER.value:
            if order.delivery and order.delivery.partner_id == user.id:
                return order
            if order.status == OrderStatus.READY_FOR_PICKUP.value and not order.delivery:
                return order

        raise ApiError("You do not have permission to view this order", 403)

    def restaurant_update_status(self, owner: User, order_id: str, next_status: str) -> Order:
        restaurant = self.restaurants.get_by_owner(owner.id, include_menu=False)
        if not restaurant:
            raise ApiError("Restaurant profile not found", 404)

        order = self.orders.get_by_id(order_id)
        if not order:
            raise ApiError("Order not found", 404)
        if order.restaurant_id != restaurant.id:
            raise ApiError("You cannot update another restaurant's order", 403)

        target = str(next_status or "").strip().upper()
        allowed = RESTAURANT_TRANSITIONS.get(order.status, set())
        if target not in allowed:
            raise ApiError(
                f"Cannot transition order from {order.status} to {target}", 400
            )

        updated = self.orders.update_status(order.id, target)
        dispatch_order_event(target, updated.to_dict())
        return updated

    def customer_cancel_order(self, customer: User, order_id: str) -> Order:
        order = self.orders.get_by_id(order_id)
        if not order:
            raise ApiError("Order not found", 404)
        if order.customer_id != customer.id:
            raise ApiError("You can only cancel your own orders", 403)
        if order.delivery is not None or order.status not in {
            OrderStatus.PLACED.value,
            OrderStatus.ACCEPTED.value,
        }:
            raise ApiError(
                f"Orders in status {order.status} cannot be cancelled", 400
            )
        updated = self.orders.update_status(order.id, OrderStatus.CANCELLED.value)
        dispatch_order_event(OrderStatus.CANCELLED.value, updated.to_dict())
        return updated
