"""DynamoDB Data Store Abstraction, Boto3 Adapter & In-Memory Local Mock (Milestone 2).

Provides a clean, testable repository interface supporting:
  1. DynamoDBLocalMockStore — deterministic in-memory simulation honoring PK/SK
     uniqueness, GSI lookups (email, owner, order, customer, restaurant, status),
     and Decimal-safe serialization. Runs with zero AWS credentials and Rs. 0 cost.
  2. Boto3DynamoDBStore — real Amazon DynamoDB adapter using Boto3 table resources,
     Query operations on GSIs (no routine full-table Scans), and explicit error handling.

This module uses Python stdlib only for the base interface and mock adapter so it
can be unit-tested in any Python 3.11+ environment without installing boto3.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from decimal import Decimal
import os
import re
from typing import Any
import uuid


VALID_ROLES = {"CUSTOMER", "RESTAURANT", "DELIVERY_PARTNER"}
VALID_ORDER_STATUSES = {
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "READY_FOR_PICKUP",
    "PICKED_UP",
    "DELIVERED",
    "REJECTED",
    "CANCELLED",
}
VALID_DELIVERY_STATUSES = {"ASSIGNED", "PICKED_UP", "DELIVERED"}
TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


_NO_ENDPOINT_VALUES = {"", "none", "null"}


def normalize_endpoint_url(raw: str | None) -> str | None:
    """Treat None, empty/whitespace strings, 'NONE', or 'null' as no custom endpoint."""
    if raw is None:
        return None
    cleaned = str(raw).strip()
    if cleaned.lower() in _NO_ENDPOINT_VALUES:
        return None
    return cleaned


def to_dynamodb_safe(value: Any) -> Any:
    """Recursively convert floats to Decimal for Boto3 DynamoDB compatibility."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, float):
        return Decimal(str(round(value, 2)))
    if isinstance(value, list):
        return [to_dynamodb_safe(v) for v in value]
    if isinstance(value, dict):
        return {k: to_dynamodb_safe(v) for k, v in value.items()}
    return value


def from_dynamodb_safe(value: Any) -> Any:
    """Recursively convert Decimal values back to JSON-serializable numbers."""
    if isinstance(value, Decimal):
        return float(value) if value % 1 else int(value)
    if isinstance(value, list):
        return [from_dynamodb_safe(v) for v in value]
    if isinstance(value, dict):
        return {k: from_dynamodb_safe(v) for k, v in value.items()}
    return value


class DynamoDBError(Exception):
    """Domain-level persistence error."""


class DuplicateRecordError(DynamoDBError):
    """Raised when a uniqueness constraint (e.g. email or order delivery) is violated."""


class ValidationError(DynamoDBError):
    """Raised when entity data fails validation."""


class FoodDeliveryStore(ABC):
    """Abstract NoSQL data access contract for all core entities."""

    # Users
    @abstractmethod
    def put_user(self, item: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def get_user(self, user_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def get_user_by_email(self, email: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def list_users_by_role(self, role: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    def update_user(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any]: ...

    # Revoked tokens
    @abstractmethod
    def revoke_token(self, jti: str, revoked_at: str | None = None) -> dict[str, Any]: ...

    @abstractmethod
    def is_token_revoked(self, jti: str) -> bool: ...

    # Restaurants
    @abstractmethod
    def put_restaurant(self, item: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def get_restaurant(self, restaurant_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def get_restaurant_by_owner(self, owner_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def list_restaurants(
        self, cuisine_origin: str | None = None, region: str | None = None
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    def update_restaurant(self, restaurant_id: str, updates: dict[str, Any]) -> dict[str, Any]: ...

    # Menus
    @abstractmethod
    def put_menu_item(self, item: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def get_menu_item(self, restaurant_id: str, food_item_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def get_menu_item_by_id(self, food_item_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def list_menu_by_restaurant(self, restaurant_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    def list_menu_by_origin(
        self, cuisine_origin: str, category: str | None = None
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    def delete_menu_item(self, restaurant_id: str, food_item_id: str) -> bool: ...

    # Orders
    @abstractmethod
    def put_order(self, item: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def get_order(self, order_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def list_orders_by_customer(self, customer_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    def list_orders_by_restaurant(self, restaurant_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    def list_orders_by_status(self, status: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    def update_order_status(
        self, order_id: str, status: str, extra: dict[str, Any] | None = None
    ) -> dict[str, Any]: ...

    # Deliveries
    @abstractmethod
    def put_delivery(self, item: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def get_delivery(self, delivery_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def get_delivery_by_order(self, order_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    def list_deliveries_by_partner(self, partner_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    def update_delivery(self, delivery_id: str, updates: dict[str, Any]) -> dict[str, Any]: ...

    # Notifications
    @abstractmethod
    def put_notification(self, item: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    def list_notifications_by_order(self, order_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    def list_notifications_by_role(self, recipient_role: str) -> list[dict[str, Any]]: ...


def _validate_user(item: dict[str, Any]) -> dict[str, Any]:
    email = str(item.get("email", "")).strip().lower()
    if not email or "@" not in email:
        raise ValidationError("A valid email address is required")
    role = str(item.get("role", "")).strip().upper()
    if role not in VALID_ROLES:
        raise ValidationError(f"Role must be one of {sorted(VALID_ROLES)}")
    password_hash = str(item.get("password_hash", "")).strip()
    if not password_hash:
        raise ValidationError("password_hash is required (never store plaintext passwords)")
    now = utc_now_iso()
    record = dict(item)
    record.setdefault("user_id", new_id("usr"))
    record["email"] = email
    record["role"] = role
    record["name"] = str(item.get("name", "")).strip() or email.split("@")[0]
    record.setdefault("phone", "")
    record.setdefault("account_status", "ACTIVE")
    record.setdefault("created_at", now)
    record["updated_at"] = now
    return record


def _validate_restaurant(item: dict[str, Any]) -> dict[str, Any]:
    if not str(item.get("owner_id", "")).strip():
        raise ValidationError("owner_id is required")
    name = str(item.get("name", "")).strip()
    if not name:
        raise ValidationError("Restaurant name is required")
    open_time = str(item.get("open_time", "07:00")).strip()
    close_time = str(item.get("close_time", "23:00")).strip()
    if not TIME_RE.match(open_time) or not TIME_RE.match(close_time):
        raise ValidationError("open_time and close_time must use HH:MM 24-hour format")
    now = utc_now_iso()
    record = dict(item)
    record.setdefault("restaurant_id", new_id("rst"))
    record["name"] = name
    record["open_time"] = open_time
    record["close_time"] = close_time
    record["cuisine_origin"] = str(item.get("cuisine_origin", "INDIAN")).upper()
    record.setdefault("region", "North Indian")
    record.setdefault("timezone", "Asia/Kolkata")
    record.setdefault("is_open", True)
    record.setdefault("created_at", now)
    record["updated_at"] = now
    return record


def _validate_menu_item(item: dict[str, Any]) -> dict[str, Any]:
    if not str(item.get("restaurant_id", "")).strip():
        raise ValidationError("restaurant_id is required")
    name = str(item.get("name", "")).strip()
    if not name:
        raise ValidationError("Food item name is required")
    price = float(item.get("price", 0))
    if price <= 0:
        raise ValidationError("Price in INR must be greater than zero")
    now = utc_now_iso()
    record = dict(item)
    record.setdefault("food_item_id", new_id("mnu"))
    record["name"] = name
    record["price_inr"] = round(price, 2)
    record["cuisine_origin"] = str(item.get("cuisine_origin", "INDIAN")).upper()
    record.setdefault("category", "Mains")
    record.setdefault("is_veg", True)
    record.setdefault("is_available", True)
    record.setdefault("created_at", now)
    record["updated_at"] = now
    return record


def _validate_order(item: dict[str, Any]) -> dict[str, Any]:
    for field in ("customer_id", "restaurant_id"):
        if not str(item.get(field, "")).strip():
            raise ValidationError(f"{field} is required")
    items = item.get("items") or []
    if not isinstance(items, list) or len(items) == 0:
        raise ValidationError("Order must include at least one food item")
    status = str(item.get("status", "PLACED")).upper()
    if status not in VALID_ORDER_STATUSES:
        raise ValidationError(f"Invalid order status: {status}")
    total_amount = float(item.get("total_amount", 0))
    if total_amount < 0:
        raise ValidationError("total_amount cannot be negative")
    now = utc_now_iso()
    record = dict(item)
    record.setdefault("order_id", new_id("ord"))
    record["status"] = status
    record.setdefault("payment_status", "PENDING")
    record["total_amount"] = round(total_amount, 2)
    record.setdefault("created_at", now)
    record["updated_at"] = now
    return record


def _validate_delivery(item: dict[str, Any]) -> dict[str, Any]:
    for field in ("order_id", "partner_id", "pickup_address", "delivery_address"):
        if not str(item.get(field, "")).strip():
            raise ValidationError(f"{field} is required")
    status = str(item.get("status", "ASSIGNED")).upper()
    if status not in VALID_DELIVERY_STATUSES:
        raise ValidationError(f"Invalid delivery status: {status}")
    now = utc_now_iso()
    record = dict(item)
    record.setdefault("delivery_id", new_id("dlv"))
    record["status"] = status
    record.setdefault("assigned_at", now)
    record.setdefault("completed_at", None)
    return record


class DynamoDBLocalMockStore(FoodDeliveryStore):
    """In-memory DynamoDB simulation preserving PK/SK and GSI semantics."""

    mode = "mock"

    def __init__(self) -> None:
        self._users: dict[str, dict[str, Any]] = {}
        self._users_by_email: dict[str, str] = {}
        self._revoked_tokens: dict[str, dict[str, Any]] = {}
        self._restaurants: dict[str, dict[str, Any]] = {}
        self._restaurants_by_owner: dict[str, str] = {}
        self._menus: dict[tuple[str, str], dict[str, Any]] = {}
        self._menus_by_id: dict[str, tuple[str, str]] = {}
        self._orders: dict[str, dict[str, Any]] = {}
        self._deliveries: dict[str, dict[str, Any]] = {}
        self._deliveries_by_order: dict[str, str] = {}
        self._notifications: dict[tuple[str, str], dict[str, Any]] = {}

    # Users
    def put_user(self, item: dict[str, Any]) -> dict[str, Any]:
        record = _validate_user(item)
        existing_id = self._users_by_email.get(record["email"])
        if existing_id and existing_id != record["user_id"]:
            raise DuplicateRecordError(f"User email already exists: {record['email']}")
        self._users[record["user_id"]] = dict(record)
        self._users_by_email[record["email"]] = record["user_id"]
        return dict(record)

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        row = self._users.get(user_id)
        return dict(row) if row else None

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        uid = self._users_by_email.get(email.strip().lower())
        return self.get_user(uid) if uid else None

    def list_users_by_role(self, role: str) -> list[dict[str, Any]]:
        target = role.strip().upper()
        return [dict(u) for u in self._users.values() if u["role"] == target]

    def update_user(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        existing = self._users.get(user_id)
        if not existing:
            raise DynamoDBError(f"User not found: {user_id}")
        merged = {**existing, **updates, "user_id": user_id, "updated_at": utc_now_iso()}
        return self.put_user(merged)

    # Revoked tokens
    def revoke_token(self, jti: str, revoked_at: str | None = None) -> dict[str, Any]:
        record = {"jti": jti, "revoked_at": revoked_at or utc_now_iso()}
        self._revoked_tokens[jti] = record
        return dict(record)

    def is_token_revoked(self, jti: str) -> bool:
        return jti in self._revoked_tokens

    # Restaurants
    def put_restaurant(self, item: dict[str, Any]) -> dict[str, Any]:
        record = _validate_restaurant(item)
        existing_owner_rest = self._restaurants_by_owner.get(record["owner_id"])
        if existing_owner_rest and existing_owner_rest != record["restaurant_id"]:
            raise DuplicateRecordError("Owner already has a registered restaurant")
        self._restaurants[record["restaurant_id"]] = dict(record)
        self._restaurants_by_owner[record["owner_id"]] = record["restaurant_id"]
        return dict(record)

    def get_restaurant(self, restaurant_id: str) -> dict[str, Any] | None:
        row = self._restaurants.get(restaurant_id)
        return dict(row) if row else None

    def get_restaurant_by_owner(self, owner_id: str) -> dict[str, Any] | None:
        rid = self._restaurants_by_owner.get(owner_id)
        return self.get_restaurant(rid) if rid else None

    def list_restaurants(
        self, cuisine_origin: str | None = None, region: str | None = None
    ) -> list[dict[str, Any]]:
        results = list(self._restaurants.values())
        if cuisine_origin and cuisine_origin.upper() != "ALL":
            origin = cuisine_origin.upper()
            results = [r for r in results if r["cuisine_origin"] == origin]
        if region and region.lower() != "all":
            reg = region.lower()
            results = [r for r in results if str(r.get("region", "")).lower() == reg]
        return [dict(r) for r in sorted(results, key=lambda x: x["name"])]

    def update_restaurant(self, restaurant_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        existing = self._restaurants.get(restaurant_id)
        if not existing:
            raise DynamoDBError(f"Restaurant not found: {restaurant_id}")
        merged = {
            **existing,
            **updates,
            "restaurant_id": restaurant_id,
            "owner_id": existing["owner_id"],
        }
        return self.put_restaurant(merged)

    # Menus
    def put_menu_item(self, item: dict[str, Any]) -> dict[str, Any]:
        record = _validate_menu_item(item)
        key = (record["restaurant_id"], record["food_item_id"])
        self._menus[key] = dict(record)
        self._menus_by_id[record["food_item_id"]] = key
        return dict(record)

    def get_menu_item(self, restaurant_id: str, food_item_id: str) -> dict[str, Any] | None:
        row = self._menus.get((restaurant_id, food_item_id))
        return dict(row) if row else None

    def get_menu_item_by_id(self, food_item_id: str) -> dict[str, Any] | None:
        key = self._menus_by_id.get(food_item_id)
        return self.get_menu_item(*key) if key else None

    def list_menu_by_restaurant(self, restaurant_id: str) -> list[dict[str, Any]]:
        rows = [v for (rid, _), v in self._menus.items() if rid == restaurant_id]
        return [dict(r) for r in sorted(rows, key=lambda x: (x["category"], x["name"]))]

    def list_menu_by_origin(
        self, cuisine_origin: str, category: str | None = None
    ) -> list[dict[str, Any]]:
        origin = cuisine_origin.upper()
        rows = [v for v in self._menus.values() if v["cuisine_origin"] == origin]
        if category and category.lower() != "all":
            cat = category.lower()
            rows = [r for r in rows if cat in str(r.get("category", "")).lower()]
        return [dict(r) for r in sorted(rows, key=lambda x: x["name"])]

    def delete_menu_item(self, restaurant_id: str, food_item_id: str) -> bool:
        key = (restaurant_id, food_item_id)
        if key not in self._menus:
            return False
        del self._menus[key]
        self._menus_by_id.pop(food_item_id, None)
        return True

    # Orders
    def put_order(self, item: dict[str, Any]) -> dict[str, Any]:
        record = _validate_order(item)
        self._orders[record["order_id"]] = dict(record)
        return dict(record)

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        row = self._orders.get(order_id)
        return dict(row) if row else None

    def list_orders_by_customer(self, customer_id: str) -> list[dict[str, Any]]:
        rows = [o for o in self._orders.values() if o["customer_id"] == customer_id]
        return [dict(r) for r in sorted(rows, key=lambda x: x["created_at"], reverse=True)]

    def list_orders_by_restaurant(self, restaurant_id: str) -> list[dict[str, Any]]:
        rows = [o for o in self._orders.values() if o["restaurant_id"] == restaurant_id]
        return [dict(r) for r in sorted(rows, key=lambda x: x["created_at"], reverse=True)]

    def list_orders_by_status(self, status: str) -> list[dict[str, Any]]:
        target = status.strip().upper()
        rows = [o for o in self._orders.values() if o["status"] == target]
        return [dict(r) for r in sorted(rows, key=lambda x: x["created_at"])]

    def update_order_status(
        self, order_id: str, status: str, extra: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        existing = self._orders.get(order_id)
        if not existing:
            raise DynamoDBError(f"Order not found: {order_id}")
        target = status.strip().upper()
        if target not in VALID_ORDER_STATUSES:
            raise ValidationError(f"Invalid order status: {target}")
        merged = {
            **existing,
            **(extra or {}),
            "status": target,
            "updated_at": utc_now_iso(),
        }
        self._orders[order_id] = dict(merged)
        return dict(merged)

    # Deliveries
    def put_delivery(self, item: dict[str, Any]) -> dict[str, Any]:
        record = _validate_delivery(item)
        existing_del_id = self._deliveries_by_order.get(record["order_id"])
        if existing_del_id and existing_del_id != record["delivery_id"]:
            raise DuplicateRecordError(
                f"Order {record['order_id']} already has an assigned delivery"
            )
        self._deliveries[record["delivery_id"]] = dict(record)
        self._deliveries_by_order[record["order_id"]] = record["delivery_id"]
        return dict(record)

    def get_delivery(self, delivery_id: str) -> dict[str, Any] | None:
        row = self._deliveries.get(delivery_id)
        return dict(row) if row else None

    def get_delivery_by_order(self, order_id: str) -> dict[str, Any] | None:
        did = self._deliveries_by_order.get(order_id)
        return self.get_delivery(did) if did else None

    def list_deliveries_by_partner(self, partner_id: str) -> list[dict[str, Any]]:
        rows = [d for d in self._deliveries.values() if d["partner_id"] == partner_id]
        return [dict(r) for r in sorted(rows, key=lambda x: x["assigned_at"], reverse=True)]

    def update_delivery(self, delivery_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        existing = self._deliveries.get(delivery_id)
        if not existing:
            raise DynamoDBError(f"Delivery not found: {delivery_id}")
        merged = {**existing, **updates, "delivery_id": delivery_id, "order_id": existing["order_id"]}
        if merged["status"] not in VALID_DELIVERY_STATUSES:
            raise ValidationError(f"Invalid delivery status: {merged['status']}")
        self._deliveries[delivery_id] = dict(merged)
        return dict(merged)

    # Notifications
    def put_notification(self, item: dict[str, Any]) -> dict[str, Any]:
        order_id = str(item.get("order_id", "")).strip()
        if not order_id:
            raise ValidationError("order_id is required for notifications")
        role = str(item.get("recipient_role", "")).strip().upper()
        if role not in VALID_ROLES:
            raise ValidationError(f"recipient_role must be one of {sorted(VALID_ROLES)}")
        record = dict(item)
        record.setdefault("notification_id", new_id("ntf"))
        record["order_id"] = order_id
        record["recipient_role"] = role
        record.setdefault("created_at", utc_now_iso())
        self._notifications[(order_id, record["notification_id"])] = dict(record)
        return dict(record)

    def list_notifications_by_order(self, order_id: str) -> list[dict[str, Any]]:
        rows = [v for (oid, _), v in self._notifications.items() if oid == str(order_id)]
        return [dict(r) for r in sorted(rows, key=lambda x: x["created_at"], reverse=True)]

    def list_notifications_by_role(self, recipient_role: str) -> list[dict[str, Any]]:
        target = recipient_role.strip().upper()
        rows = [v for v in self._notifications.values() if v["recipient_role"] == target]
        return [dict(r) for r in sorted(rows, key=lambda x: x["created_at"], reverse=True)]


class Boto3DynamoDBStore(FoodDeliveryStore):
    """Real Amazon DynamoDB adapter using Boto3 resources and GSI Queries."""

    mode = "dynamodb"

    def __init__(
        self,
        region_name: str | None = None,
        table_prefix: str | None = None,
        endpoint_url: str | None = None,
        resource: Any | None = None,
    ) -> None:
        self.region_name = (region_name or os.getenv("AWS_REGION") or "ap-south-1").strip()
        self.table_prefix = table_prefix if table_prefix is not None else os.getenv(
            "DYNAMODB_TABLE_PREFIX", "nextgen_food_"
        )
        raw_endpoint = (
            endpoint_url if endpoint_url is not None else os.getenv("DYNAMODB_ENDPOINT_URL")
        )
        self.endpoint_url = normalize_endpoint_url(raw_endpoint)

        if resource is not None:
            self._ddb = resource
        else:
            import boto3  # type: ignore

            kwargs: dict[str, Any] = {"region_name": self.region_name}
            if self.endpoint_url is not None:
                kwargs["endpoint_url"] = self.endpoint_url
            self._ddb = boto3.resource("dynamodb", **kwargs)

        self._users = self._ddb.Table(f"{self.table_prefix}users")
        self._revoked = self._ddb.Table(f"{self.table_prefix}revoked_tokens")
        self._restaurants = self._ddb.Table(f"{self.table_prefix}restaurants")
        self._menus = self._ddb.Table(f"{self.table_prefix}menus")
        self._orders = self._ddb.Table(f"{self.table_prefix}orders")
        self._delivery = self._ddb.Table(f"{self.table_prefix}delivery")
        self._notifications = self._ddb.Table(f"{self.table_prefix}notifications")

    @staticmethod
    def _key_eq(attr: str, val: Any):
        from boto3.dynamodb.conditions import Key  # type: ignore

        return Key(attr).eq(val)

    def _query_index(self, table: Any, index_name: str, key_expr: Any, forward: bool = True) -> list[dict[str, Any]]:
        resp = table.query(
            IndexName=index_name,
            KeyConditionExpression=key_expr,
            ScanIndexForward=forward,
        )
        return [from_dynamodb_safe(item) for item in resp.get("Items", [])]

    # Users
    def put_user(self, item: dict[str, Any]) -> dict[str, Any]:
        record = _validate_user(item)
        existing = self.get_user_by_email(record["email"])
        if existing and existing["user_id"] != record["user_id"]:
            raise DuplicateRecordError(f"User email already exists: {record['email']}")
        self._users.put_item(Item=to_dynamodb_safe(record))
        return record

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        item = self._users.get_item(Key={"user_id": user_id}).get("Item")
        return from_dynamodb_safe(item) if item else None

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        items = self._query_index(
            self._users, "gsi_email", self._key_eq("email", email.strip().lower())
        )
        return items[0] if items else None

    def list_users_by_role(self, role: str) -> list[dict[str, Any]]:
        return self._query_index(
            self._users, "gsi_role", self._key_eq("role", role.strip().upper())
        )

    def update_user(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        existing = self.get_user(user_id)
        if not existing:
            raise DynamoDBError(f"User not found: {user_id}")
        return self.put_user({**existing, **updates, "user_id": user_id})

    # Revoked tokens
    def revoke_token(self, jti: str, revoked_at: str | None = None) -> dict[str, Any]:
        record = {"jti": jti, "revoked_at": revoked_at or utc_now_iso()}
        self._revoked.put_item(Item=record)
        return record

    def is_token_revoked(self, jti: str) -> bool:
        return "Item" in self._revoked.get_item(Key={"jti": jti})

    # Restaurants
    def put_restaurant(self, item: dict[str, Any]) -> dict[str, Any]:
        record = _validate_restaurant(item)
        self._restaurants.put_item(Item=to_dynamodb_safe(record))
        return record

    def get_restaurant(self, restaurant_id: str) -> dict[str, Any] | None:
        item = self._restaurants.get_item(Key={"restaurant_id": restaurant_id}).get("Item")
        return from_dynamodb_safe(item) if item else None

    def get_restaurant_by_owner(self, owner_id: str) -> dict[str, Any] | None:
        items = self._query_index(
            self._restaurants, "gsi_owner", self._key_eq("owner_id", owner_id)
        )
        return items[0] if items else None

    def list_restaurants(
        self, cuisine_origin: str | None = None, region: str | None = None
    ) -> list[dict[str, Any]]:
        if cuisine_origin and cuisine_origin.upper() in {"INDIAN", "INTERNATIONAL"}:
            key_expr = self._key_eq("cuisine_origin", cuisine_origin.upper())
            if region and region.lower() != "all":
                key_expr = key_expr & self._key_eq("region", region)
            return self._query_index(self._restaurants, "gsi_origin_region", key_expr)
        indian = self._query_index(
            self._restaurants, "gsi_origin_region", self._key_eq("cuisine_origin", "INDIAN")
        )
        intl = self._query_index(
            self._restaurants, "gsi_origin_region", self._key_eq("cuisine_origin", "INTERNATIONAL")
        )
        return indian + intl

    def update_restaurant(self, restaurant_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        existing = self.get_restaurant(restaurant_id)
        if not existing:
            raise DynamoDBError(f"Restaurant not found: {restaurant_id}")
        return self.put_restaurant({**existing, **updates, "restaurant_id": restaurant_id})

    # Menus
    def put_menu_item(self, item: dict[str, Any]) -> dict[str, Any]:
        record = _validate_menu_item(item)
        self._menus.put_item(Item=to_dynamodb_safe(record))
        return record

    def get_menu_item(self, restaurant_id: str, food_item_id: str) -> dict[str, Any] | None:
        item = self._menus.get_item(
            Key={"restaurant_id": restaurant_id, "food_item_id": food_item_id}
        ).get("Item")
        return from_dynamodb_safe(item) if item else None

    def get_menu_item_by_id(self, food_item_id: str) -> dict[str, Any] | None:
        items = self._query_index(
            self._menus, "gsi_food_item", self._key_eq("food_item_id", food_item_id)
        )
        return items[0] if items else None

    def list_menu_by_restaurant(self, restaurant_id: str) -> list[dict[str, Any]]:
        resp = self._menus.query(KeyConditionExpression=self._key_eq("restaurant_id", restaurant_id))
        return [from_dynamodb_safe(i) for i in resp.get("Items", [])]

    def list_menu_by_origin(
        self, cuisine_origin: str, category: str | None = None
    ) -> list[dict[str, Any]]:
        key_expr = self._key_eq("cuisine_origin", cuisine_origin.upper())
        if category and category.lower() != "all":
            key_expr = key_expr & self._key_eq("category", category)
        return self._query_index(self._menus, "gsi_origin_category", key_expr)

    def delete_menu_item(self, restaurant_id: str, food_item_id: str) -> bool:
        existing = self.get_menu_item(restaurant_id, food_item_id)
        if not existing:
            return False
        self._menus.delete_item(
            Key={"restaurant_id": restaurant_id, "food_item_id": food_item_id}
        )
        return True

    # Orders
    def put_order(self, item: dict[str, Any]) -> dict[str, Any]:
        record = _validate_order(item)
        self._orders.put_item(Item=to_dynamodb_safe(record))
        return record

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        item = self._orders.get_item(Key={"order_id": order_id}).get("Item")
        return from_dynamodb_safe(item) if item else None

    def list_orders_by_customer(self, customer_id: str) -> list[dict[str, Any]]:
        return self._query_index(
            self._orders,
            "gsi_customer_orders",
            self._key_eq("customer_id", customer_id),
            forward=False,
        )

    def list_orders_by_restaurant(self, restaurant_id: str) -> list[dict[str, Any]]:
        return self._query_index(
            self._orders,
            "gsi_restaurant_orders",
            self._key_eq("restaurant_id", restaurant_id),
            forward=False,
        )

    def list_orders_by_status(self, status: str) -> list[dict[str, Any]]:
        return self._query_index(
            self._orders,
            "gsi_status_orders",
            self._key_eq("status", status.strip().upper()),
            forward=True,
        )

    def update_order_status(
        self, order_id: str, status: str, extra: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        existing = self.get_order(order_id)
        if not existing:
            raise DynamoDBError(f"Order not found: {order_id}")
        merged = {**existing, **(extra or {}), "status": status.strip().upper()}
        return self.put_order(merged)

    # Deliveries
    def put_delivery(self, item: dict[str, Any]) -> dict[str, Any]:
        record = _validate_delivery(item)
        existing = self.get_delivery_by_order(record["order_id"])
        if existing and existing["delivery_id"] != record["delivery_id"]:
            raise DuplicateRecordError(f"Order {record['order_id']} already has a delivery")
        self._delivery.put_item(Item=to_dynamodb_safe(record))
        return record

    def get_delivery(self, delivery_id: str) -> dict[str, Any] | None:
        item = self._delivery.get_item(Key={"delivery_id": delivery_id}).get("Item")
        return from_dynamodb_safe(item) if item else None

    def get_delivery_by_order(self, order_id: str) -> dict[str, Any] | None:
        items = self._query_index(
            self._delivery, "gsi_order", self._key_eq("order_id", order_id)
        )
        return items[0] if items else None

    def list_deliveries_by_partner(self, partner_id: str) -> list[dict[str, Any]]:
        return self._query_index(
            self._delivery,
            "gsi_partner_deliveries",
            self._key_eq("partner_id", partner_id),
            forward=False,
        )

    def update_delivery(self, delivery_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        existing = self.get_delivery(delivery_id)
        if not existing:
            raise DynamoDBError(f"Delivery not found: {delivery_id}")
        return self.put_delivery({**existing, **updates, "delivery_id": delivery_id})

    # Notifications
    def put_notification(self, item: dict[str, Any]) -> dict[str, Any]:
        order_id = str(item.get("order_id", "")).strip()
        if not order_id:
            raise ValidationError("order_id is required for notifications")
        role = str(item.get("recipient_role", "")).strip().upper()
        if role not in VALID_ROLES:
            raise ValidationError(f"recipient_role must be one of {sorted(VALID_ROLES)}")
        record = dict(item)
        record.setdefault("notification_id", new_id("ntf"))
        record["order_id"] = order_id
        record["recipient_role"] = role
        record.setdefault("created_at", utc_now_iso())
        self._notifications.put_item(Item=to_dynamodb_safe(record))
        return record

    def list_notifications_by_order(self, order_id: str) -> list[dict[str, Any]]:
        resp = self._notifications.query(
            KeyConditionExpression=self._key_eq("order_id", str(order_id)),
            ScanIndexForward=False,
        )
        return [from_dynamodb_safe(i) for i in resp.get("Items", [])]

    def list_notifications_by_role(self, recipient_role: str) -> list[dict[str, Any]]:
        return self._query_index(
            self._notifications,
            "gsi_recipient_role",
            self._key_eq("recipient_role", recipient_role.strip().upper()),
            forward=False,
        )


def create_store(backend: str | None = None) -> FoodDeliveryStore:
    """Factory selecting mock (default, Rs. 0) or live Boto3 DynamoDB adapter."""
    resolved = (backend or os.getenv("DATA_BACKEND") or "mock").strip().lower()
    if resolved == "dynamodb":
        return Boto3DynamoDBStore()
    return DynamoDBLocalMockStore()
