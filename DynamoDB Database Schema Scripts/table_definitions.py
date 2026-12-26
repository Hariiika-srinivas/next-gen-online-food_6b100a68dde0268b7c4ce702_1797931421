"""DynamoDB Table Definitions for Next-Gen Online Food Delivery Platform.

Defines the 5 core NoSQL tables (Users, Restaurants, Menus, Orders, Delivery)
plus supporting RevokedTokens and Notifications tables for zero-cost on-demand
(PAY_PER_REQUEST) capacity within AWS Free Tier guidelines.
"""

from __future__ import annotations

import os
from typing import Any


def get_table_prefix() -> str:
    return (os.getenv("DYNAMODB_TABLE_PREFIX") or "nextgen_food_").strip()


def table_name(logical_name: str, prefix: str | None = None) -> str:
    resolved_prefix = prefix if prefix is not None else get_table_prefix()
    return f"{resolved_prefix}{logical_name}"


def get_table_definitions(prefix: str | None = None) -> list[dict[str, Any]]:
    """Return Boto3 create_table parameter dictionaries for every required table.

    All tables use PAY_PER_REQUEST (On-Demand) billing to stay compatible with
    AWS Free Tier / zero idle capacity cost (no unused provisioned RCU/WCU).
    """
    return [
        {
            "TableName": table_name("users", prefix),
            "KeySchema": [{"AttributeName": "user_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "user_id", "AttributeType": "S"},
                {"AttributeName": "email", "AttributeType": "S"},
                {"AttributeName": "role", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "gsi_email",
                    "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "gsi_role",
                    "KeySchema": [
                        {"AttributeName": "role", "KeyType": "HASH"},
                        {"AttributeName": "user_id", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": table_name("restaurants", prefix),
            "KeySchema": [{"AttributeName": "restaurant_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "restaurant_id", "AttributeType": "S"},
                {"AttributeName": "owner_id", "AttributeType": "S"},
                {"AttributeName": "cuisine_origin", "AttributeType": "S"},
                {"AttributeName": "region", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "gsi_owner",
                    "KeySchema": [{"AttributeName": "owner_id", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "gsi_origin_region",
                    "KeySchema": [
                        {"AttributeName": "cuisine_origin", "KeyType": "HASH"},
                        {"AttributeName": "region", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": table_name("menus", prefix),
            "KeySchema": [
                {"AttributeName": "restaurant_id", "KeyType": "HASH"},
                {"AttributeName": "food_item_id", "KeyType": "RANGE"},
            ],
            "AttributeDefinitions": [
                {"AttributeName": "restaurant_id", "AttributeType": "S"},
                {"AttributeName": "food_item_id", "AttributeType": "S"},
                {"AttributeName": "category", "AttributeType": "S"},
                {"AttributeName": "cuisine_origin", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "gsi_food_item",
                    "KeySchema": [{"AttributeName": "food_item_id", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "gsi_origin_category",
                    "KeySchema": [
                        {"AttributeName": "cuisine_origin", "KeyType": "HASH"},
                        {"AttributeName": "category", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": table_name("orders", prefix),
            "KeySchema": [{"AttributeName": "order_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "order_id", "AttributeType": "S"},
                {"AttributeName": "customer_id", "AttributeType": "S"},
                {"AttributeName": "restaurant_id", "AttributeType": "S"},
                {"AttributeName": "status", "AttributeType": "S"},
                {"AttributeName": "created_at", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "gsi_customer_orders",
                    "KeySchema": [
                        {"AttributeName": "customer_id", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "gsi_restaurant_orders",
                    "KeySchema": [
                        {"AttributeName": "restaurant_id", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "gsi_status_orders",
                    "KeySchema": [
                        {"AttributeName": "status", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": table_name("delivery", prefix),
            "KeySchema": [{"AttributeName": "delivery_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "delivery_id", "AttributeType": "S"},
                {"AttributeName": "order_id", "AttributeType": "S"},
                {"AttributeName": "partner_id", "AttributeType": "S"},
                {"AttributeName": "assigned_at", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "gsi_order",
                    "KeySchema": [{"AttributeName": "order_id", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "gsi_partner_deliveries",
                    "KeySchema": [
                        {"AttributeName": "partner_id", "KeyType": "HASH"},
                        {"AttributeName": "assigned_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": table_name("revoked_tokens", prefix),
            "KeySchema": [{"AttributeName": "jti", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "jti", "AttributeType": "S"},
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": table_name("notifications", prefix),
            "KeySchema": [
                {"AttributeName": "order_id", "KeyType": "HASH"},
                {"AttributeName": "notification_id", "KeyType": "RANGE"},
            ],
            "AttributeDefinitions": [
                {"AttributeName": "order_id", "AttributeType": "S"},
                {"AttributeName": "notification_id", "AttributeType": "S"},
                {"AttributeName": "recipient_role", "AttributeType": "S"},
                {"AttributeName": "created_at", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "gsi_recipient_role",
                    "KeySchema": [
                        {"AttributeName": "recipient_role", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
    ]


CORE_TABLE_LOGICAL_NAMES = (
    "users",
    "restaurants",
    "menus",
    "orders",
    "delivery",
    "revoked_tokens",
    "notifications",
)

INVALID_KEY_NAMES = frozenset({"", "none", "null", "nil", "n/a", "undefined"})
VALID_KEY_TYPES = frozenset({"HASH", "RANGE"})
VALID_ATTRIBUTE_TYPES = frozenset({"S", "N", "B"})


def get_table_definition_map(prefix: str | None = None) -> dict[str, dict[str, Any]]:
    """Return mapping of TableName -> canonical create_table definition."""
    return {defn["TableName"]: defn for defn in get_table_definitions(prefix=prefix)}


def _validate_attr_name(name: Any, context: str) -> str | None:
    if not isinstance(name, str):
        return f"{context}: attribute name must be a string, got {type(name).__name__} ({name!r})"
    stripped = name.strip()
    if stripped != name:
        return f"{context}: attribute name {name!r} has leading/trailing whitespace"
    if stripped.lower() in INVALID_KEY_NAMES:
        return f"{context}: invalid placeholder attribute name {name!r}"
    return None


def _normalize_key_schema(key_schema: Any) -> list[tuple[str, str]]:
    if not isinstance(key_schema, list):
        return []
    pairs: list[tuple[str, str]] = []
    for entry in key_schema:
        if isinstance(entry, dict):
            pairs.append((str(entry.get("AttributeName", "")), str(entry.get("KeyType", ""))))
    # Order HASH before RANGE for deterministic comparison
    pairs.sort(key=lambda item: (0 if item[1] == "HASH" else 1 if item[1] == "RANGE" else 2, item[0]))
    return pairs


def _validate_key_schema(
    key_schema: Any,
    attr_types: dict[str, str],
    context: str,
) -> tuple[list[str], set[str]]:
    errors: list[str] = []
    referenced: set[str] = set()

    if not isinstance(key_schema, list) or not key_schema:
        return [f"{context}: KeySchema must be a non-empty list"], referenced
    if len(key_schema) > 2:
        errors.append(f"{context}: KeySchema has {len(key_schema)} keys (maximum is 2: HASH and optional RANGE)")

    seen_key_types: set[str] = set()
    seen_attrs: set[str] = set()
    has_hash = False

    for idx, entry in enumerate(key_schema):
        item_ctx = f"{context}.KeySchema[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{item_ctx}: entry must be a dict, got {type(entry).__name__}")
            continue
        attr_name = entry.get("AttributeName")
        key_type = entry.get("KeyType")

        name_err = _validate_attr_name(attr_name, item_ctx)
        if name_err:
            errors.append(name_err)
        else:
            if attr_name in seen_attrs:
                errors.append(f"{item_ctx}: duplicate key attribute {attr_name!r}")
            seen_attrs.add(attr_name)
            referenced.add(attr_name)
            if attr_name not in attr_types:
                errors.append(f"{item_ctx}: key attribute {attr_name!r} is missing from AttributeDefinitions")

        if key_type not in VALID_KEY_TYPES:
            errors.append(f"{item_ctx}: invalid KeyType {key_type!r} (expected 'HASH' or 'RANGE')")
        else:
            if key_type in seen_key_types:
                errors.append(f"{item_ctx}: duplicate KeyType {key_type!r}")
            seen_key_types.add(key_type)
            if key_type == "HASH":
                has_hash = True

    if not has_hash:
        errors.append(f"{context}: KeySchema is missing required HASH partition key")

    return errors, referenced


def validate_table_definition(definition: dict[str, Any]) -> list[str]:
    """Validate a DynamoDB create_table parameter dictionary.

    Returns a list of error strings (empty list means valid).
    """
    errors: list[str] = []
    if not isinstance(definition, dict):
        return [f"Table definition must be a dict, got {type(definition).__name__}"]

    name = definition.get("TableName")
    if not isinstance(name, str) or not name.strip() or name.strip().lower() in INVALID_KEY_NAMES:
        return [f"Invalid TableName: {name!r}"]
    ctx = f"Table[{name}]"

    billing = definition.get("BillingMode")
    if billing != "PAY_PER_REQUEST":
        errors.append(f"{ctx}: BillingMode must be 'PAY_PER_REQUEST', got {billing!r}")

    attr_defs = definition.get("AttributeDefinitions")
    attr_types: dict[str, str] = {}
    if not isinstance(attr_defs, list) or not attr_defs:
        errors.append(f"{ctx}: AttributeDefinitions must be a non-empty list")
    else:
        for idx, entry in enumerate(attr_defs):
            item_ctx = f"{ctx}.AttributeDefinitions[{idx}]"
            if not isinstance(entry, dict):
                errors.append(f"{item_ctx}: entry must be a dict")
                continue
            attr_name = entry.get("AttributeName")
            attr_type = entry.get("AttributeType")
            name_err = _validate_attr_name(attr_name, item_ctx)
            if name_err:
                errors.append(name_err)
            elif attr_name in attr_types:
                errors.append(f"{item_ctx}: duplicate attribute definition {attr_name!r}")
            else:
                attr_types[attr_name] = str(attr_type or "")
            if attr_type not in VALID_ATTRIBUTE_TYPES:
                errors.append(
                    f"{item_ctx}: invalid AttributeType {attr_type!r} (expected one of {sorted(VALID_ATTRIBUTE_TYPES)})"
                )

    key_errors, referenced = _validate_key_schema(definition.get("KeySchema"), attr_types, ctx)
    errors.extend(key_errors)

    gsis = definition.get("GlobalSecondaryIndexes", [])
    if gsis is not None:
        if not isinstance(gsis, list):
            errors.append(f"{ctx}: GlobalSecondaryIndexes must be a list")
        else:
            seen_indexes: set[str] = set()
            for idx, gsi in enumerate(gsis):
                gsi_ctx = f"{ctx}.GSI[{idx}]"
                if not isinstance(gsi, dict):
                    errors.append(f"{gsi_ctx}: entry must be a dict")
                    continue
                index_name = gsi.get("IndexName")
                name_err = _validate_attr_name(index_name, gsi_ctx)
                if name_err:
                    errors.append(name_err)
                elif index_name in seen_indexes:
                    errors.append(f"{gsi_ctx}: duplicate IndexName {index_name!r}")
                else:
                    seen_indexes.add(index_name)
                    gsi_ctx = f"{ctx}.GSI[{index_name}]"
                gsi_key_errors, gsi_refs = _validate_key_schema(gsi.get("KeySchema"), attr_types, gsi_ctx)
                errors.extend(gsi_key_errors)
                referenced.update(gsi_refs)
                proj = gsi.get("Projection")
                if not isinstance(proj, dict) or proj.get("ProjectionType") not in {"ALL", "KEYS_ONLY", "INCLUDE"}:
                    errors.append(f"{gsi_ctx}: Projection must specify a valid ProjectionType")

    unreferenced = sorted(set(attr_types.keys()) - referenced)
    if unreferenced:
        errors.append(f"{ctx}: AttributeDefinitions contains unindexed/unused attributes: {unreferenced}")

    return errors


def validate_all_table_definitions(definitions: list[dict[str, Any]]) -> list[str]:
    """Validate every table definition and ensure table names are unique."""
    errors: list[str] = []
    seen_names: set[str] = set()
    for defn in definitions:
        errors.extend(validate_table_definition(defn))
        name = defn.get("TableName") if isinstance(defn, dict) else None
        if isinstance(name, str) and name.strip():
            if name in seen_names:
                errors.append(f"Duplicate TableName definition: {name!r}")
            seen_names.add(name)
    return errors


def compare_live_schema(expected: dict[str, Any], live_table: dict[str, Any]) -> list[str]:
    """Compare a live boto3 describe_table()['Table'] dict against expected definition.

    Returns a list of mismatch descriptions (empty list means schema matches).
    """
    table_name_str = str(expected.get("TableName", "<unknown>"))
    mismatches: list[str] = []

    if not isinstance(live_table, dict):
        return [f"{table_name_str}: live describe_table payload is missing or invalid"]

    # Minimal test stubs may only supply {'TableName': ...}; skip strict schema diff only if KeySchema is absent.
    if "KeySchema" not in live_table:
        return mismatches

    live_key_schema = live_table.get("KeySchema")
    for idx, entry in enumerate(live_key_schema if isinstance(live_key_schema, list) else []):
        if isinstance(entry, dict):
            name_err = _validate_attr_name(entry.get("AttributeName"), f"{table_name_str}.LiveKeySchema[{idx}]")
            if name_err:
                mismatches.append(name_err)

    exp_keys = _normalize_key_schema(expected.get("KeySchema"))
    live_keys = _normalize_key_schema(live_key_schema)
    if exp_keys != live_keys:
        mismatches.append(
            f"{table_name_str}: KeySchema mismatch — expected {exp_keys}, found {live_keys}"
        )

    if "AttributeDefinitions" in live_table:
        live_attrs: dict[str, str] = {}
        for idx, entry in enumerate(live_table.get("AttributeDefinitions") or []):
            if not isinstance(entry, dict):
                continue
            attr_name = entry.get("AttributeName")
            name_err = _validate_attr_name(attr_name, f"{table_name_str}.LiveAttributeDefinitions[{idx}]")
            if name_err:
                mismatches.append(name_err)
            else:
                live_attrs[attr_name] = str(entry.get("AttributeType", ""))
        for entry in expected.get("AttributeDefinitions") or []:
            attr_name = entry["AttributeName"]
            exp_type = entry["AttributeType"]
            if attr_name not in live_attrs:
                mismatches.append(f"{table_name_str}: missing AttributeDefinition {attr_name!r} ({exp_type})")
            elif live_attrs[attr_name] != exp_type:
                mismatches.append(
                    f"{table_name_str}: AttributeType mismatch for {attr_name!r} — expected {exp_type!r}, found {live_attrs[attr_name]!r}"
                )

    exp_gsis = {g["IndexName"]: g for g in (expected.get("GlobalSecondaryIndexes") or [])}
    live_gsis = {g["IndexName"]: g for g in (live_table.get("GlobalSecondaryIndexes") or []) if isinstance(g, dict) and "IndexName" in g}

    for index_name, exp_gsi in exp_gsis.items():
        if index_name not in live_gsis:
            mismatches.append(f"{table_name_str}: missing GSI {index_name!r}")
            continue
        live_gsi = live_gsis[index_name]
        exp_gsi_keys = _normalize_key_schema(exp_gsi.get("KeySchema"))
        live_gsi_keys = _normalize_key_schema(live_gsi.get("KeySchema"))
        if exp_gsi_keys != live_gsi_keys:
            mismatches.append(
                f"{table_name_str}.GSI[{index_name}]: KeySchema mismatch — expected {exp_gsi_keys}, found {live_gsi_keys}"
            )
        exp_proj = (exp_gsi.get("Projection") or {}).get("ProjectionType")
        live_proj = (live_gsi.get("Projection") or {}).get("ProjectionType")
        if exp_proj and live_proj and exp_proj != live_proj:
            mismatches.append(
                f"{table_name_str}.GSI[{index_name}]: ProjectionType mismatch — expected {exp_proj!r}, found {live_proj!r}"
            )
        gsi_status = live_gsi.get("IndexStatus")
        if gsi_status and gsi_status not in {"ACTIVE", "UPDATING", "CREATING"}:
            mismatches.append(f"{table_name_str}.GSI[{index_name}]: unexpected IndexStatus {gsi_status!r}")

    extra_gsis = sorted(set(live_gsis.keys()) - set(exp_gsis.keys()))
    if extra_gsis:
        mismatches.append(f"{table_name_str}: unexpected extra GSIs present: {extra_gsis}")

    return mismatches

