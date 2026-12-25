"""Unit tests for DynamoDB schemas and local mock adapter (stdlib unittest)."""

from __future__ import annotations

import os
import sys
import unittest

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from unittest.mock import patch

from dynamodb_adapter import (  # noqa: E402
    DuplicateRecordError,
    DynamoDBLocalMockStore,
    ValidationError,
    create_store,
    from_dynamodb_safe,
    normalize_endpoint_url,
    to_dynamodb_safe,
)
from table_definitions import CORE_TABLE_LOGICAL_NAMES, get_table_definitions  # noqa: E402


class TestTableDefinitions(unittest.TestCase):
    def test_all_required_tables_defined_with_on_demand_billing(self):
        defs = get_table_definitions(prefix="test_")
        names = [d["TableName"] for d in defs]
        for logical in CORE_TABLE_LOGICAL_NAMES:
            self.assertIn(f"test_{logical}", names)
        for d in defs:
            self.assertEqual(d["BillingMode"], "PAY_PER_REQUEST")
            self.assertTrue(len(d["KeySchema"]) >= 1)


class TestDynamoDBLocalMockStore(unittest.TestCase):
    def setUp(self):
        self.store = DynamoDBLocalMockStore()

    def test_user_crud_and_unique_email(self):
        u = self.store.put_user({
            "name": "Aarav Sharma",
            "email": "AARAV@Example.com",
            "password_hash": "pbkdf2:sha256:hashed",
            "role": "CUSTOMER",
            "phone": "+91 98765 01001",
        })
        self.assertEqual(u["email"], "aarav@example.com")
        self.assertEqual(self.store.get_user_by_email("aarav@example.com")["user_id"], u["user_id"])
        self.assertEqual(len(self.store.list_users_by_role("CUSTOMER")), 1)

        with self.assertRaises(DuplicateRecordError):
            self.store.put_user({
                "name": "Duplicate",
                "email": "aarav@example.com",
                "password_hash": "hash2",
                "role": "CUSTOMER",
            })

    def test_user_requires_password_hash(self):
        with self.assertRaises(ValidationError):
            self.store.put_user({
                "name": "Bad",
                "email": "bad@example.com",
                "password_hash": "",
                "role": "CUSTOMER",
            })

    def test_restaurant_and_menu_queries(self):
        rest = self.store.put_restaurant({
            "owner_id": "usr_owner1",
            "name": "Punjab Dhaba",
            "cuisine_origin": "INDIAN",
            "region": "North Indian",
            "open_time": "08:00",
            "close_time": "23:00",
        })
        self.assertEqual(
            self.store.get_restaurant_by_owner("usr_owner1")["restaurant_id"],
            rest["restaurant_id"],
        )
        item = self.store.put_menu_item({
            "restaurant_id": rest["restaurant_id"],
            "name": "Dal Makhani",
            "category": "Curries",
            "cuisine_origin": "INDIAN",
            "price": 249.50,
            "is_veg": True,
        })
        self.assertEqual(item["price_inr"], 249.5)
        self.assertEqual(len(self.store.list_menu_by_restaurant(rest["restaurant_id"])), 1)
        self.assertEqual(
            self.store.get_menu_item_by_id(item["food_item_id"])["name"],
            "Dal Makhani",
        )
        self.assertEqual(len(self.store.list_menu_by_origin("INDIAN", "Curries")), 1)
        self.assertTrue(self.store.delete_menu_item(rest["restaurant_id"], item["food_item_id"]))
        self.assertIsNone(self.store.get_menu_item_by_id(item["food_item_id"]))

    def test_order_and_delivery_lifecycle_with_duplicate_guard(self):
        order = self.store.put_order({
            "customer_id": "usr_cust1",
            "restaurant_id": "rst_1",
            "items": [{"food_item_id": "mnu_1", "name": "Masala Dosa", "qty": 2, "price": 120}],
            "total_amount": 291.0,
        })
        self.assertEqual(order["status"], "PLACED")
        self.assertEqual(len(self.store.list_orders_by_customer("usr_cust1")), 1)
        self.assertEqual(len(self.store.list_orders_by_restaurant("rst_1")), 1)

        updated = self.store.update_order_status(order["order_id"], "READY_FOR_PICKUP")
        self.assertEqual(updated["status"], "READY_FOR_PICKUP")
        self.assertEqual(len(self.store.list_orders_by_status("READY_FOR_PICKUP")), 1)

        dlv = self.store.put_delivery({
            "order_id": order["order_id"],
            "partner_id": "usr_partner1",
            "pickup_address": "MG Road, Bengaluru",
            "delivery_address": "Indiranagar, Bengaluru",
        })
        self.assertEqual(self.store.get_delivery_by_order(order["order_id"])["delivery_id"], dlv["delivery_id"])

        with self.assertRaises(DuplicateRecordError):
            self.store.put_delivery({
                "order_id": order["order_id"],
                "partner_id": "usr_partner2",
                "pickup_address": "MG Road",
                "delivery_address": "Indiranagar",
            })

        delivered = self.store.update_delivery(dlv["delivery_id"], {"status": "DELIVERED"})
        self.assertEqual(delivered["status"], "DELIVERED")
        self.assertEqual(len(self.store.list_deliveries_by_partner("usr_partner1")), 1)

    def test_token_revocation_and_decimal_helpers(self):
        self.assertFalse(self.store.is_token_revoked("jti-123"))
        self.store.revoke_token("jti-123")
        self.assertTrue(self.store.is_token_revoked("jti-123"))

        safe = to_dynamodb_safe({"price": 199.75, "ok": True, "nested": [{"x": 10.5}]})
        roundtrip = from_dynamodb_safe(safe)
        self.assertEqual(roundtrip, {"price": 199.75, "ok": True, "nested": [{"x": 10.5}]})

    def test_notifications_crud_and_role_query(self):
        n1 = self.store.put_notification({
            "order_id": "ord_100",
            "recipient_role": "CUSTOMER",
            "event_type": "ORDER_PLACED",
            "subject": "Order Placed",
            "message": "Confirmed",
        })
        self.store.put_notification({
            "order_id": "ord_100",
            "recipient_role": "RESTAURANT",
            "event_type": "RESTAURANT_NEW_ORDER",
            "subject": "New Order",
            "message": "Action required",
        })
        self.assertEqual(len(self.store.list_notifications_by_order("ord_100")), 2)
        cust_notes = self.store.list_notifications_by_role("CUSTOMER")
        self.assertEqual(len(cust_notes), 1)
        self.assertEqual(cust_notes[0]["notification_id"], n1["notification_id"])


class _FakeTable:
    def __init__(self, name: str):
        self.name = name
        self.ops: list[str] = []
        self.items: list[dict] = []

    def put_item(self, Item):
        self.ops.append("put_item")
        self.items.append(dict(Item))
        return {}

    def get_item(self, Key):
        self.ops.append("get_item")
        for it in self.items:
            if all(it.get(k) == v for k, v in Key.items()):
                return {"Item": dict(it)}
        return {}

    def delete_item(self, Key):
        self.ops.append("delete_item")
        return {}

    def query(self, **kwargs):
        self.ops.append("query")
        return {"Items": list(self.items)}

    def scan(self, **kwargs):
        raise AssertionError(f"Unexpected DynamoDB Scan on table {self.name}!")


class _FakeDynamoResource:
    def __init__(self):
        self.tables: dict[str, _FakeTable] = {}

    def Table(self, name: str):
        if name not in self.tables:
            self.tables[name] = _FakeTable(name)
        return self.tables[name]


class TestBoto3AdapterNoScan(unittest.TestCase):
    def test_boto3_adapter_binds_all_7_tables_without_scan(self):
        from dynamodb_adapter import Boto3DynamoDBStore

        res = _FakeDynamoResource()
        store = Boto3DynamoDBStore(
            region_name="ap-south-1", table_prefix="nextgen_food_", resource=res
        )
        # Verify all 7 tables were wired cleanly
        expected = {
            "nextgen_food_users",
            "nextgen_food_revoked_tokens",
            "nextgen_food_restaurants",
            "nextgen_food_menus",
            "nextgen_food_orders",
            "nextgen_food_delivery",
            "nextgen_food_notifications",
        }
        self.assertEqual(set(res.tables.keys()), expected)

        # Avoid importing boto3.dynamodb.conditions.Key in stdlib-only env
        store._key_eq = lambda attr, val: (attr, val)
        saved = store.put_notification({
            "order_id": "ord_boto_1",
            "recipient_role": "CUSTOMER",
            "event_type": "ORDER_PLACED",
            "subject": "Confirmed",
            "message": "Your order is confirmed",
        })
        self.assertEqual(saved["order_id"], "ord_boto_1")
        notes = store.list_notifications_by_order("ord_boto_1")
        self.assertEqual(len(notes), 1)
        by_role = store.list_notifications_by_role("CUSTOMER")
        self.assertEqual(len(by_role), 1)
        self.assertNotIn("scan", res.tables["nextgen_food_notifications"].ops)

    def test_boto3_list_restaurants_and_menus_paginated_case_insensitive_no_scan(self):
        from decimal import Decimal
        from dynamodb_adapter import Boto3DynamoDBStore

        class _PaginatedTable(_FakeTable):
            def __init__(self, name: str, pages_by_origin: dict[str, list[dict]]):
                super().__init__(name)
                self._pages_by_origin = pages_by_origin
                self.query_calls: list[dict] = []

            def query(self, **kwargs):
                self.ops.append("query")
                self.query_calls.append(dict(kwargs))
                key_expr = kwargs.get("KeyConditionExpression")
                origin = key_expr[1] if isinstance(key_expr, tuple) else None
                pages = self._pages_by_origin.get(origin, [])
                start_idx = int((kwargs.get("ExclusiveStartKey") or {}).get("page", 0))
                if start_idx >= len(pages):
                    return {"Items": []}
                resp = {"Items": pages[start_idx]}
                if start_idx + 1 < len(pages):
                    resp["LastEvaluatedKey"] = {"page": start_idx + 1}
                return resp

        class _PaginatedResource:
            def __init__(self):
                self.tables = {
                    "nextgen_food_restaurants": _PaginatedTable(
                        "nextgen_food_restaurants",
                        {
                            "INDIAN": [
                                [{"restaurant_id": "rst_1", "name": "Punjab Dhaba", "cuisine_origin": "INDIAN", "region": "North Indian", "rating": Decimal("4.8")}],
                                [{"restaurant_id": "rst_2", "name": "Bangalore Darshini", "cuisine_origin": "INDIAN", "region": "South Indian", "rating": Decimal("4.9")}],
                            ],
                            "INTERNATIONAL": [
                                [{"restaurant_id": "rst_3", "name": "Tokyo Bowl", "cuisine_origin": "INTERNATIONAL", "region": "Japanese", "rating": Decimal("4.6")}],
                            ],
                        },
                    ),
                    "nextgen_food_menus": _PaginatedTable(
                        "nextgen_food_menus",
                        {
                            "INDIAN": [
                                [{"restaurant_id": "rst_1", "food_item_id": "mnu_1", "name": "Dal Makhani", "cuisine_origin": "INDIAN", "category": "Curries", "price_inr": Decimal("249.50")}],
                                [{"restaurant_id": "rst_2", "food_item_id": "mnu_2", "name": "Masala Dosa", "cuisine_origin": "INDIAN", "category": "Tiffin & Dosas", "price_inr": Decimal("120")}],
                            ],
                            "INTERNATIONAL": [
                                [{"restaurant_id": "rst_3", "food_item_id": "mnu_3", "name": "Truffle Ramen", "cuisine_origin": "INTERNATIONAL", "category": "Noodles", "price_inr": Decimal("380")}],
                            ],
                        },
                    ),
                }

            def Table(self, name: str):
                if name not in self.tables:
                    self.tables[name] = _FakeTable(name)
                return self.tables[name]

        res = _PaginatedResource()
        store = Boto3DynamoDBStore(region_name="ap-south-1", table_prefix="nextgen_food_", resource=res)
        store._key_eq = lambda attr, val: (attr, val)

        # All restaurants across INDIAN + INTERNATIONAL and multiple pages
        all_rests = store.list_restaurants()
        self.assertEqual([r["restaurant_id"] for r in all_rests], ["rst_2", "rst_1", "rst_3"])
        self.assertEqual(all_rests[1]["rating"], 4.8)
        self.assertNotIn("scan", res.tables["nextgen_food_restaurants"].ops)
        self.assertEqual(
            {c["IndexName"] for c in res.tables["nextgen_food_restaurants"].query_calls},
            {"gsi_origin_region"},
        )

        # Case-insensitive region filter and 'All Regions' passthrough
        south = store.list_restaurants(cuisine_origin="INDIAN", region="south indian")
        self.assertEqual([r["restaurant_id"] for r in south], ["rst_2"])
        all_regions = store.list_restaurants(region="All Regions")
        self.assertEqual(len(all_regions), 3)

        # All menu items across both origins and multiple pages (zero Scan)
        all_items = store.list_all_menu_items()
        self.assertEqual([i["food_item_id"] for i in all_items], ["mnu_1", "mnu_2", "mnu_3"])
        self.assertEqual(all_items[0]["price_inr"], 249.5)
        self.assertEqual(all_items[1]["price_inr"], 120)
        self.assertNotIn("scan", res.tables["nextgen_food_menus"].ops)
        self.assertEqual(
            {c["IndexName"] for c in res.tables["nextgen_food_menus"].query_calls},
            {"gsi_origin_category"},
        )

        # Case-insensitive category substring filter
        curries = store.list_menu_by_origin("indian", category="curries")
        self.assertEqual([i["food_item_id"] for i in curries], ["mnu_1"])

    def test_validation_normalizes_empty_and_none_gsi_keys_and_string_booleans(self):
        rest = self.store_fixture().put_restaurant({
            "owner_id": "usr_norm",
            "name": "Norm Kitchen",
            "cuisine_origin": None,
            "region": "   ",
            "is_open": "false",
        })
        self.assertEqual(rest["cuisine_origin"], "INDIAN")
        self.assertEqual(rest["region"], "North Indian")
        self.assertIs(rest["is_open"], False)

        item = self.store_fixture().put_menu_item({
            "restaurant_id": rest["restaurant_id"],
            "name": "Norm Dish",
            "cuisine_origin": "international",
            "category": None,
            "price_inr": 199,
            "is_veg": "false",
            "is_available": "true",
        })
        self.assertEqual(item["cuisine_origin"], "INTERNATIONAL")
        self.assertEqual(item["category"], "Mains")
        self.assertEqual(item["price_inr"], 199.0)
        self.assertIs(item["is_veg"], False)
        self.assertIs(item["is_available"], True)

    def test_boto3_query_errors_propagate_instead_of_returning_empty(self):
        from dynamodb_adapter import Boto3DynamoDBStore

        class _ErrorTable(_FakeTable):
            def query(self, **kwargs):
                raise RuntimeError("AccessDeniedException: simulated IAM failure")

        class _ErrorResource:
            def Table(self, name: str):
                return _ErrorTable(name)

        store = Boto3DynamoDBStore(
            region_name="ap-south-1",
            table_prefix="nextgen_food_",
            resource=_ErrorResource(),
        )
        store._key_eq = lambda attr, val: (attr, val)
        with self.assertRaises(RuntimeError):
            store.list_restaurants()
        with self.assertRaises(RuntimeError):
            store.list_all_menu_items()

    @staticmethod
    def store_fixture():
        return DynamoDBLocalMockStore()


class _FakeBoto3Module:
    def __init__(self):
        self.resource_calls: list[tuple[tuple, dict]] = []
        self.client_calls: list[tuple[tuple, dict]] = []

    def resource(self, *args, **kwargs):
        self.resource_calls.append((args, dict(kwargs)))
        return _FakeDynamoResource()

    def client(self, *args, **kwargs):
        self.client_calls.append((args, dict(kwargs)))

        class _FakeClient:
            def describe_table(self, TableName):
                return {"Table": {"TableName": TableName}}

        return _FakeClient()


class TestEndpointUrlHandling(unittest.TestCase):
    def test_normalize_endpoint_url(self):
        for empty_val in (None, "", "   ", "NONE", "none", "None", "null", "NULL", " Null "):
            self.assertIsNone(normalize_endpoint_url(empty_val), repr(empty_val))
        self.assertEqual(
            normalize_endpoint_url("  http://localhost:8000  "),
            "http://localhost:8000",
        )

    def test_boto3_resource_omits_endpoint_url_for_empty_none_null(self):
        from dynamodb_adapter import Boto3DynamoDBStore

        for env_val in ("", "NONE", "none", "null", "NULL"):
            fake_boto3 = _FakeBoto3Module()
            with patch.dict(
                os.environ,
                {"AWS_REGION": "ap-south-1", "DYNAMODB_ENDPOINT_URL": env_val},
                clear=False,
            ), patch.dict(sys.modules, {"boto3": fake_boto3}):
                store = Boto3DynamoDBStore()
            self.assertIsNone(store.endpoint_url)
            self.assertEqual(store.region_name, "ap-south-1")
            args, kwargs = fake_boto3.resource_calls[0]
            self.assertEqual(args, ("dynamodb",))
            self.assertEqual(kwargs, {"region_name": "ap-south-1"})
            self.assertNotIn("endpoint_url", kwargs)

    def test_boto3_resource_explicit_none_overrides_env_and_preserves_custom_url(self):
        from dynamodb_adapter import Boto3DynamoDBStore

        fake_boto3 = _FakeBoto3Module()
        with patch.dict(
            os.environ,
            {"AWS_REGION": "ap-south-1", "DYNAMODB_ENDPOINT_URL": "http://localhost:8000"},
            clear=False,
        ), patch.dict(sys.modules, {"boto3": fake_boto3}):
            store_override = Boto3DynamoDBStore(endpoint_url="NONE")
            store_custom = Boto3DynamoDBStore()

        self.assertIsNone(store_override.endpoint_url)
        self.assertNotIn("endpoint_url", fake_boto3.resource_calls[0][1])
        self.assertEqual(store_custom.endpoint_url, "http://localhost:8000")
        self.assertEqual(
            fake_boto3.resource_calls[1][1],
            {"region_name": "ap-south-1", "endpoint_url": "http://localhost:8000"},
        )

    def test_init_tables_client_omits_endpoint_url_for_none_and_null(self):
        import init_tables

        for raw in ("", "NONE", "null"):
            fake_boto3 = _FakeBoto3Module()
            with patch.dict(
                os.environ,
                {"AWS_REGION": "ap-south-1", "DYNAMODB_ENDPOINT_URL": raw},
                clear=False,
            ), patch.dict(sys.modules, {"boto3": fake_boto3}):
                args = init_tables.parse_args(["--apply"])
                self.assertIsNone(args.endpoint_url)
                rc = init_tables.run_init(args)
            self.assertEqual(rc, 0)
            c_args, c_kwargs = fake_boto3.client_calls[0]
            self.assertEqual(c_args, ("dynamodb",))
            self.assertEqual(c_kwargs, {"region_name": "ap-south-1"})
            self.assertNotIn("endpoint_url", c_kwargs)

        cli_args = init_tables.parse_args(["--apply", "--endpoint-url", "NONE"])
        self.assertIsNone(cli_args.endpoint_url)
        local_args = init_tables.parse_args(["--apply", "--endpoint-url", "http://localhost:8000"])
        self.assertEqual(local_args.endpoint_url, "http://localhost:8000")

    def test_seed_dynamodb_and_local_mock_mode(self):
        import seed_dynamodb

        for raw in ("", "NONE", "null"):
            with patch.dict(
                os.environ,
                {"AWS_REGION": "ap-south-1", "DYNAMODB_ENDPOINT_URL": raw},
                clear=False,
            ):
                args = seed_dynamodb.parse_args(["--dry-run"])
                self.assertIsNone(args.endpoint_url)
                store = create_store("mock")
                self.assertIsInstance(store, DynamoDBLocalMockStore)


if __name__ == "__main__":
    unittest.main()
