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


class TestSchemaValidationAndDrift(unittest.TestCase):
    @staticmethod
    def _build_matching_describe(definition: dict) -> dict:
        return {
            "Table": {
                "TableName": definition["TableName"],
                "TableStatus": "ACTIVE",
                "ItemCount": 0,
                "KeySchema": list(definition["KeySchema"]),
                "AttributeDefinitions": list(definition["AttributeDefinitions"]),
                "GlobalSecondaryIndexes": [
                    {
                        "IndexName": g["IndexName"],
                        "KeySchema": list(g["KeySchema"]),
                        "Projection": dict(g["Projection"]),
                        "IndexStatus": "ACTIVE",
                    }
                    for g in definition.get("GlobalSecondaryIndexes", [])
                ],
            }
        }

    def test_canonical_definitions_pass_validation_and_restaurants_has_no_sort_key(self):
        from table_definitions import (
            get_table_definition_map,
            validate_all_table_definitions,
        )

        defs = get_table_definitions(prefix="nextgen_food_")
        self.assertEqual(len(defs), 7)
        self.assertEqual(validate_all_table_definitions(defs), [])

        def_map = get_table_definition_map(prefix="nextgen_food_")
        rest_def = def_map["nextgen_food_restaurants"]
        self.assertEqual(
            rest_def["KeySchema"],
            [{"AttributeName": "restaurant_id", "KeyType": "HASH"}],
        )
        self.assertNotIn("RANGE", [k["KeyType"] for k in rest_def["KeySchema"]])
        self.assertNotIn("None", [a["AttributeName"] for a in rest_def["AttributeDefinitions"]])

    def test_validator_rejects_none_null_empty_missing_hash_and_bad_attributes(self):
        import copy
        from table_definitions import get_table_definition_map, validate_table_definition

        base = get_table_definition_map(prefix="nextgen_food_")["nextgen_food_restaurants"]

        # Reject literal 'None', 'none', 'null', None, '', whitespace in KeySchema + AttributeDefinitions
        for bad_name in ("None", "none", "null", "NULL", None, "", "   ", " restaurant_id "):
            bad_def = copy.deepcopy(base)
            bad_def["KeySchema"].append({"AttributeName": bad_name, "KeyType": "RANGE"})
            bad_def["AttributeDefinitions"].append({"AttributeName": bad_name, "AttributeType": "S"})
            errs = validate_table_definition(bad_def)
            self.assertTrue(errs, f"Expected validation error for key name {bad_name!r}")

        # Missing HASH key
        no_hash = copy.deepcopy(base)
        no_hash["KeySchema"] = [{"AttributeName": "restaurant_id", "KeyType": "RANGE"}]
        self.assertTrue(any("HASH" in e for e in validate_table_definition(no_hash)))

        # Invalid KeyType
        bad_key_type = copy.deepcopy(base)
        bad_key_type["KeySchema"] = [{"AttributeName": "restaurant_id", "KeyType": "SORT"}]
        self.assertTrue(any("KeyType" in e for e in validate_table_definition(bad_key_type)))

        # Missing AttributeDefinition for key attribute
        missing_attr = copy.deepcopy(base)
        missing_attr["AttributeDefinitions"] = [
            a for a in missing_attr["AttributeDefinitions"] if a["AttributeName"] != "restaurant_id"
        ]
        self.assertTrue(any("AttributeDefinitions" in e for e in validate_table_definition(missing_attr)))

        # Duplicate key attribute
        dup_key = copy.deepcopy(base)
        dup_key["KeySchema"] = [
            {"AttributeName": "restaurant_id", "KeyType": "HASH"},
            {"AttributeName": "restaurant_id", "KeyType": "RANGE"},
        ]
        self.assertTrue(any("duplicate" in e.lower() for e in validate_table_definition(dup_key)))

        # Invalid BillingMode
        bad_billing = copy.deepcopy(base)
        bad_billing["BillingMode"] = "PROVISIONED"
        self.assertTrue(any("BillingMode" in e for e in validate_table_definition(bad_billing)))

        # Unused AttributeDefinition
        extra_attr = copy.deepcopy(base)
        extra_attr["AttributeDefinitions"].append({"AttributeName": "unused_col", "AttributeType": "S"})
        self.assertTrue(any("unindexed/unused" in e for e in validate_table_definition(extra_attr)))

        # Bad GSI KeySchema
        bad_gsi = copy.deepcopy(base)
        bad_gsi["GlobalSecondaryIndexes"][0]["KeySchema"] = [{"AttributeName": "None", "KeyType": "HASH"}]
        self.assertTrue(any("GSI" in e for e in validate_table_definition(bad_gsi)))

    def test_compare_live_schema_catches_exact_aws_none_sort_key_bug(self):
        from table_definitions import compare_live_schema, get_table_definition_map

        expected = get_table_definition_map(prefix="nextgen_food_")["nextgen_food_restaurants"]
        broken_live = {
            "TableName": "nextgen_food_restaurants",
            "TableStatus": "ACTIVE",
            "KeySchema": [
                {"AttributeName": "restaurant_id", "KeyType": "HASH"},
                {"AttributeName": "None", "KeyType": "RANGE"},
            ],
            "AttributeDefinitions": [
                {"AttributeName": "None", "AttributeType": "S"},
                {"AttributeName": "cuisine_origin", "AttributeType": "S"},
                {"AttributeName": "owner_id", "AttributeType": "S"},
                {"AttributeName": "region", "AttributeType": "S"},
                {"AttributeName": "restaurant_id", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "gsi_owner",
                    "KeySchema": [{"AttributeName": "owner_id", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                    "IndexStatus": "ACTIVE",
                },
                {
                    "IndexName": "gsi_origin_region",
                    "KeySchema": [
                        {"AttributeName": "cuisine_origin", "KeyType": "HASH"},
                        {"AttributeName": "region", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                    "IndexStatus": "ACTIVE",
                },
            ],
        }
        mismatches = compare_live_schema(expected, broken_live)
        self.assertTrue(any("'None'" in m for m in mismatches))
        self.assertTrue(any("KeySchema mismatch" in m for m in mismatches))

    def test_init_tables_detects_schema_drift_and_supports_verify_only(self):
        import init_tables
        from table_definitions import get_table_definitions

        defs = get_table_definitions(prefix="nextgen_food_")

        class _LiveClient:
            def __init__(self, break_restaurants: bool):
                self.break_restaurants = break_restaurants
                self.create_calls = 0

            def describe_table(self, TableName: str):
                for d in defs:
                    if d["TableName"] == TableName:
                        payload = TestSchemaValidationAndDrift._build_matching_describe(d)
                        if self.break_restaurants and TableName == "nextgen_food_restaurants":
                            payload["Table"]["KeySchema"].append({"AttributeName": "None", "KeyType": "RANGE"})
                            payload["Table"]["AttributeDefinitions"].append({"AttributeName": "None", "AttributeType": "S"})
                        return payload
                raise AssertionError(f"Unexpected table {TableName}")

            def create_table(self, **kwargs):
                self.create_calls += 1

        # Healthy verify-only passes
        ok_client = _LiveClient(break_restaurants=False)
        self.assertEqual(init_tables.run_init(init_tables.parse_args(["--verify-only"]), client=ok_client), 0)
        self.assertEqual(ok_client.create_calls, 0)

        # Broken restaurants schema fails both --verify-only and --apply without touching AWS
        bad_client = _LiveClient(break_restaurants=True)
        self.assertEqual(init_tables.run_init(init_tables.parse_args(["--verify-only"]), client=bad_client), 1)
        self.assertEqual(init_tables.run_init(init_tables.parse_args(["--apply"]), client=bad_client), 1)
        self.assertEqual(bad_client.create_calls, 0)

        # Invalid local definition aborts before contacting client
        import copy
        bad_defs = copy.deepcopy(defs)
        bad_defs[1]["KeySchema"].append({"AttributeName": "None", "KeyType": "RANGE"})
        with patch.object(init_tables, "get_table_definitions", return_value=bad_defs):
            self.assertEqual(init_tables.run_init(init_tables.parse_args(["--dry-run"])), 1)

    def test_boto3_verify_tables_raises_schema_mismatch_on_none_sort_key(self):
        from dynamodb_adapter import Boto3DynamoDBStore, DynamoDBSchemaMismatchError
        from table_definitions import get_table_definitions

        defs = get_table_definitions(prefix="nextgen_food_")

        class _DriftClient:
            def describe_table(self, TableName: str):
                for d in defs:
                    if d["TableName"] == TableName:
                        payload = TestSchemaValidationAndDrift._build_matching_describe(d)
                        if TableName == "nextgen_food_restaurants":
                            payload["Table"]["KeySchema"].append({"AttributeName": "None", "KeyType": "RANGE"})
                            payload["Table"]["AttributeDefinitions"].append({"AttributeName": "None", "AttributeType": "S"})
                        return payload
                raise AssertionError(f"Unexpected table {TableName}")

        store = Boto3DynamoDBStore(
            region_name="ap-south-1",
            table_prefix="nextgen_food_",
            resource=_FakeDynamoResource(),
            client=_DriftClient(),
        )
        with self.assertRaises(DynamoDBSchemaMismatchError):
            store.verify_tables()
        health = store.health_check()
        self.assertFalse(health["dynamodbConnected"])
        self.assertEqual(health["tablesMismatched"], ["nextgen_food_restaurants"])
        self.assertIn("nextgen_food_restaurants", health["schemaMismatches"])


class TestSeedIdempotencyAndPreflight(unittest.TestCase):
    def test_seed_dry_run_validates_all_15_restaurants_and_80_dishes(self):
        import io
        from contextlib import redirect_stdout
        import seed_dynamodb

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = seed_dynamodb.run_seed(seed_dynamodb.parse_args(["--dry-run"]))
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("15 restaurants (10 Indian / 5 International)", out)
        self.assertIn("80 dishes (64 Indian / 16 International)", out)
        self.assertIn("No AWS API calls made", out)

        restaurants, raw_items = seed_dynamodb.load_seed_literals()
        menu_items = seed_dynamodb.normalize_menu_entries(raw_items)
        rest_records, menu_records = seed_dynamodb.build_seed_records(restaurants, menu_items)
        self.assertEqual(len(rest_records), 15)
        self.assertEqual(len(menu_records), 80)
        for _key, r in rest_records:
            self.assertTrue(r["restaurant_id"].startswith("rst_"))
            self.assertNotIn("None", r)
        self.assertEqual(menu_records[0]["food_item_id"], "mnu_001")
        self.assertEqual(menu_records[-1]["food_item_id"], "mnu_080")
        for m in menu_records:
            self.assertNotIn("None", m)

    def test_seed_apply_aborts_on_broken_restaurants_schema_before_writing(self):
        import seed_dynamodb
        from table_definitions import get_table_definition_map

        def_map = get_table_definition_map(prefix="nextgen_food_")

        class _BrokenSchemaClient:
            def describe_table(self, TableName: str):
                d = def_map[TableName]
                payload = TestSchemaValidationAndDrift._build_matching_describe(d)
                if TableName == "nextgen_food_restaurants":
                    payload["Table"]["KeySchema"].append({"AttributeName": "None", "KeyType": "RANGE"})
                    payload["Table"]["AttributeDefinitions"].append({"AttributeName": "None", "AttributeType": "S"})
                return payload

        store = DynamoDBLocalMockStore()
        rc = seed_dynamodb.run_seed(
            seed_dynamodb.parse_args(["--apply", "--region", "ap-south-1"]),
            store=store,
            client=_BrokenSchemaClient(),
        )
        self.assertEqual(rc, 1)
        self.assertEqual(store.list_restaurants(), [])
        self.assertEqual(store.list_all_menu_items(), [])

    def test_seed_apply_is_idempotent_and_preserves_existing_records(self):
        import io
        from contextlib import redirect_stdout
        import seed_dynamodb
        from table_definitions import get_table_definition_map

        def_map = get_table_definition_map(prefix="nextgen_food_")

        class _OkSchemaClient:
            def describe_table(self, TableName: str):
                return TestSchemaValidationAndDrift._build_matching_describe(def_map[TableName])

        store = DynamoDBLocalMockStore()
        client = _OkSchemaClient()
        args = seed_dynamodb.parse_args(["--apply", "--region", "ap-south-1"])

        # First run inserts all 15 restaurants & 80 menu items
        out1 = io.StringIO()
        with redirect_stdout(out1):
            rc1 = seed_dynamodb.run_seed(args, store=store, client=client)
        self.assertEqual(rc1, 0)
        self.assertIn("Restaurants: 15 inserted, 0 skipped.", out1.getvalue())
        self.assertIn("Menu items: 80 inserted, 0 skipped.", out1.getvalue())
        self.assertEqual(len(store.list_restaurants()), 15)
        self.assertEqual(len(store.list_all_menu_items()), 80)

        # Modify one existing restaurant and one existing dish to prove re-run never overwrites
        first_rest = store.list_restaurants()[0]
        store.update_restaurant(first_rest["restaurant_id"], {"name": "Custom Preserved Kitchen"})
        first_dish = store.get_menu_item(first_rest["restaurant_id"], store.list_menu_by_restaurant(first_rest["restaurant_id"])[0]["food_item_id"])
        store.put_menu_item({**first_dish, "price": 999.0})

        # Second run inserts 0, skips 15 & 80, keeps custom edits intact
        out2 = io.StringIO()
        with redirect_stdout(out2):
            rc2 = seed_dynamodb.run_seed(args, store=store, client=client)
        self.assertEqual(rc2, 0)
        self.assertIn("Restaurants: 0 inserted, 15 skipped.", out2.getvalue())
        self.assertIn("Menu items: 0 inserted, 80 skipped.", out2.getvalue())
        self.assertEqual(store.get_restaurant(first_rest["restaurant_id"])["name"], "Custom Preserved Kitchen")
        self.assertEqual(
            store.get_menu_item(first_dish["restaurant_id"], first_dish["food_item_id"])["price_inr"],
            999.0,
        )
        self.assertEqual(len(store.list_restaurants()), 15)
        self.assertEqual(len(store.list_all_menu_items()), 80)

    def test_seed_apply_boto3_conditional_put_and_pagination_counts(self):
        import io
        from contextlib import redirect_stdout
        from dynamodb_adapter import Boto3DynamoDBStore
        import seed_dynamodb
        from table_definitions import get_table_definition_map

        def_map = get_table_definition_map(prefix="nextgen_food_")

        class _ConditionalError(Exception):
            def __init__(self):
                super().__init__("ConditionalCheckFailedException")
                self.response = {"Error": {"Code": "ConditionalCheckFailedException"}}

        class _ConditionalTable(_FakeTable):
            def __init__(self, name: str, pk_fields: tuple[str, ...]):
                super().__init__(name)
                self.pk_fields = pk_fields
                self.by_key: dict[tuple, dict] = {}
                self.conditions_seen = 0

            def put_item(self, Item, ConditionExpression=None):
                self.ops.append("put_item")
                if ConditionExpression is not None:
                    self.conditions_seen += 1
                key = tuple(Item[k] for k in self.pk_fields)
                if ConditionExpression is not None and key in self.by_key:
                    raise _ConditionalError()
                self.by_key[key] = dict(Item)
                self.items = list(self.by_key.values())
                return {}

            def get_item(self, Key):
                self.ops.append("get_item")
                key = tuple(Key[k] for k in self.pk_fields)
                row = self.by_key.get(key)
                return {"Item": dict(row)} if row else {}

            def query(self, **kwargs):
                self.ops.append("query")
                key_expr = kwargs.get("KeyConditionExpression")
                attr, val = key_expr if isinstance(key_expr, tuple) else (None, None)
                matched = [dict(it) for it in self.by_key.values() if attr is None or it.get(attr) == val]
                # Paginate 4 items per page to exercise ExclusiveStartKey / LastEvaluatedKey
                start = int((kwargs.get("ExclusiveStartKey") or {}).get("offset", 0))
                page_size = 4
                chunk = matched[start : start + page_size]
                resp: dict = {"Items": chunk}
                if start + page_size < len(matched):
                    resp["LastEvaluatedKey"] = {"offset": start + page_size}
                return resp

        class _ConditionalResource:
            def __init__(self):
                self.tables = {
                    "nextgen_food_restaurants": _ConditionalTable("nextgen_food_restaurants", ("restaurant_id",)),
                    "nextgen_food_menus": _ConditionalTable("nextgen_food_menus", ("restaurant_id", "food_item_id")),
                }

            def Table(self, name: str):
                if name not in self.tables:
                    self.tables[name] = _FakeTable(name)
                return self.tables[name]

        class _OkClient:
            def describe_table(self, TableName: str):
                return TestSchemaValidationAndDrift._build_matching_describe(def_map[TableName])

        res = _ConditionalResource()
        client = _OkClient()
        store = Boto3DynamoDBStore(
            region_name="ap-south-1",
            table_prefix="nextgen_food_",
            resource=res,
            client=client,
        )
        store._key_eq = lambda attr, val: (attr, val)
        store._attr_not_exists = lambda attr: ("not_exists", attr)

        # Verify pure restaurant_id HASH-only insert & retrieval (zero 'None' key, zero Scan)
        out1 = io.StringIO()
        with redirect_stdout(out1):
            rc1 = seed_dynamodb.run_seed(seed_dynamodb.parse_args(["--apply"]), store=store, client=client)
        self.assertEqual(rc1, 0)
        self.assertEqual(res.tables["nextgen_food_restaurants"].conditions_seen, 15)
        self.assertEqual(res.tables["nextgen_food_menus"].conditions_seen, 80)
        self.assertNotIn("scan", res.tables["nextgen_food_restaurants"].ops)
        self.assertNotIn("scan", res.tables["nextgen_food_menus"].ops)
        self.assertIn("Catalog after seed: 15 restaurants (10 Indian / 5 Intl), 80 dishes (64 Indian / 16 Intl).", out1.getvalue())
        for row in res.tables["nextgen_food_restaurants"].by_key.values():
            self.assertNotIn("None", row)
        for row in res.tables["nextgen_food_menus"].by_key.values():
            self.assertNotIn("None", row)

        # Re-run skips all 15 & 80 and counts remain exact across paginated queries
        out2 = io.StringIO()
        with redirect_stdout(out2):
            rc2 = seed_dynamodb.run_seed(seed_dynamodb.parse_args(["--apply"]), store=store, client=client)
        self.assertEqual(rc2, 0)
        self.assertIn("Restaurants: 0 inserted, 15 skipped.", out2.getvalue())
        self.assertIn("Menu items: 0 inserted, 80 skipped.", out2.getvalue())

        # Direct _put_if_absent handles ConditionalCheckFailedException as skipped
        sample_rest = next(iter(res.tables["nextgen_food_restaurants"].by_key.values()))
        inserted = seed_dynamodb._put_if_absent(
            store,
            "_restaurants",
            sample_rest,
            key_name="restaurant_id",
            fallback_put=store.put_restaurant,
        )
        self.assertFalse(inserted)


if __name__ == "__main__":
    unittest.main()
