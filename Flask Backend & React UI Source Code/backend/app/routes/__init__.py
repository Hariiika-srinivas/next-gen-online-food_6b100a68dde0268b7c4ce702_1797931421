from app.routes.auth import auth_bp
from app.routes.customer import customer_bp
from app.routes.delivery import delivery_bp
from app.routes.notifications import notifications_bp
from app.routes.orders import orders_bp
from app.routes.restaurant import restaurant_bp

__all__ = [
    "auth_bp",
    "customer_bp",
    "restaurant_bp",
    "delivery_bp",
    "orders_bp",
    "notifications_bp",
]
