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
