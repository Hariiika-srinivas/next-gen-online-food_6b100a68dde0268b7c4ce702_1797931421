"""Zero-Cost-Safe DynamoDB Catalog Seed Preview/Loader (Milestone 2).

Reads the authoritative 15 restaurants and 80 dishes from
`Flask Backend & React UI Source Code/backend/app/services/seed_service.py`
without duplicating dish data or importing Flask.

Usage:
    python3 seed_dynamodb.py --dry-run
    python3 seed_dynamodb.py --apply --region ap-south-1
"""

from __future__ import annotations

import argparse
import ast
import os
from pathlib import Path
import sys
from typing import Any

from dynamodb_adapter import (
    DuplicateRecordError,
    _validate_menu_item,
    _validate_restaurant,
    normalize_endpoint_url,
)
from table_definitions import compare_live_schema, get_table_definition_map

REPO_ROOT = Path(__file__).resolve().parent.parent
SEED_FILE = (
    REPO_ROOT
    / "Flask Backend & React UI Source Code"
    / "backend"
    / "app"
    / "services"
    / "seed_service.py"
)


def _safe_eval(node: ast.AST) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_safe_eval(node.operand)
    if isinstance(node, ast.List):
        return [_safe_eval(el) for el in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(_safe_eval(el) for el in node.elts)
    if isinstance(node, ast.Dict):
        return {_safe_eval(k): _safe_eval(v) for k, v in zip(node.keys, node.values) if k is not None}
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "Decimal"
        and len(node.args) == 1
        and isinstance(node.args[0], ast.Constant)
    ):
        return float(str(node.args[0].value))
    raise ValueError(f"Unsupported AST node in seed literal: {type(node).__name__}")


def load_seed_literals(path: Path = SEED_FILE) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    restaurants: list[dict[str, Any]] = []
    menu_items: list[dict[str, Any]] = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name == "RESTAURANT_SEED_DATA":
                restaurants = _safe_eval(node.value)
            elif name == "MENU_SEED_DATA":
                menu_items = _safe_eval(node.value)
    return restaurants, menu_items


def normalize_menu_entries(raw_menu_items: list[Any]) -> list[dict[str, Any]]:
    menu_items: list[dict[str, Any]] = []
    for entry in raw_menu_items:
        if isinstance(entry, tuple) and len(entry) == 16:
            (
                rest_key, name, category, cuisine, origin, region, spice, portion,
                tags, trending, desc, ingredients, price_inr, image_url, is_veg, prep_mins,
            ) = entry
            menu_items.append({
                "rest_key": rest_key,
                "name": name,
                "category": category,
                "cuisine": cuisine,
                "cuisine_origin": origin,
                "region": region,
                "spice_level": spice,
                "portion_info": portion,
                "tags": tags,
                "is_trending": bool(trending),
                "description": desc,
                "ingredients": ingredients,
                "price": float(price_inr),
                "image_url": image_url,
                "is_veg": bool(is_veg),
                "prep_minutes": int(prep_mins),
            })
        elif isinstance(entry, dict):
            menu_items.append(dict(entry))
    return menu_items


def build_seed_records(
    restaurants: list[dict[str, Any]],
    menu_items: list[dict[str, Any]],
) -> tuple[list[tuple[str, dict[str, Any]]], list[dict[str, Any]]]:
    """Build canonical restaurant and menu records preserving original IDs."""
    restaurant_records: list[tuple[str, dict[str, Any]]] = []
    rest_ids: dict[str, str] = {}
    for entry in restaurants:
        key = str(entry["key"])
        record = _validate_restaurant({
            "restaurant_id": f"rst_{key}",
            "owner_id": f"usr_owner_{key}",
            "name": entry["name"],
            "cuisine": entry["cuisine"],
            "cuisine_origin": entry.get("cuisine_origin", "INDIAN"),
            "region": entry.get("region", entry["cuisine"]),
            "country_or_state": entry.get("country_or_state", "India"),
            "description": entry.get("description", ""),
            "address": entry["address"],
            "phone": entry.get("phone", ""),
            "image_url": entry.get("image_url", ""),
            "rating": float(entry.get("rating", 4.6)),
            "delivery_time_mins": int(entry.get("delivery_time_mins", 30)),
            "open_time": "07:00",
            "close_time": "23:00",
            "timezone": "Asia/Kolkata",
        })
        restaurant_records.append((key, record))
        rest_ids[key] = record["restaurant_id"]

    menu_records: list[dict[str, Any]] = []
    for idx, item in enumerate(menu_items, start=1):
        rid = rest_ids.get(str(item.get("rest_key") or item.get("restaurant_key")))
        if not rid:
            raise ValueError(
                f"Menu item #{idx} ({item.get('name')!r}) references unknown restaurant key "
                f"{item.get('rest_key') or item.get('restaurant_key')!r}"
            )
        record = _validate_menu_item({
            "restaurant_id": rid,
            "food_item_id": f"mnu_{idx:03d}",
            "name": item["name"],
            "category": item.get("category", "Mains"),
            "cuisine": item.get("cuisine", "Indian"),
            "cuisine_origin": item.get("cuisine_origin", "INDIAN"),
            "region": item.get("region", "North Indian"),
            "spice_level": item.get("spice_level", "Medium"),
            "portion_info": item.get("portion_info", "Serves 1"),
            "tags": item.get("tags", ""),
            "is_trending": bool(item.get("is_trending", False)),
            "description": item.get("description", ""),
            "ingredients": item.get("ingredients", ""),
            "price": float(item["price"]),
            "image_url": item.get("image_url", ""),
            "is_veg": bool(item.get("is_veg", True)),
            "prep_minutes": int(item.get("prep_minutes", 20)),
            "is_available": True,
        })
        menu_records.append(record)

    return restaurant_records, menu_records


def validate_live_catalog_schemas(client: Any, prefix: str) -> list[str]:
    """Validate live restaurants and menus table schemas via DescribeTable before any write."""
    expected_map = get_table_definition_map(prefix=prefix)
    errors: list[str] = []
    for logical in ("restaurants", "menus"):
        name = f"{prefix}{logical}"
        expected = expected_map[name]
        try:
            desc = client.describe_table(TableName=name)
        except Exception as exc:
            code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
            errors.append(f"{name}: DescribeTable failed ({code or type(exc).__name__}: {exc})")
            continue
        live_table = (desc or {}).get("Table") or {}
        status = live_table.get("TableStatus")
        if status and status not in {"ACTIVE", "UPDATING"}:
            errors.append(f"{name}: TableStatus is {status!r} (expected ACTIVE)")
            continue
        errors.extend(compare_live_schema(expected, live_table))
    return errors


def _put_if_absent(
    store: Any,
    table_attr: str,
    record: dict[str, Any],
    *,
    key_name: str,
    fallback_put: Any,
) -> bool:
    """Insert record only if absent. Returns True if inserted, False if skipped."""
    table = getattr(store, table_attr, None)
    if table is not None and hasattr(store, "_attr_not_exists") and hasattr(store, "_put_item_checked"):
        try:
            store._put_item_checked(
                table,
                record,
                condition=store._attr_not_exists(key_name),
                conflict_message=f"{key_name}={record.get(key_name)} already exists",
            )
            return True
        except DuplicateRecordError:
            return False
    fallback_put(record)
    return True


def _count_catalog(store: Any) -> tuple[int, int, int, int]:
    """Return (restaurants_total, restaurants_indian, dishes_total, dishes_indian) via paginated GSI Query."""
    restaurants = store.list_restaurants()
    dishes = store.list_all_menu_items()
    rest_indian = sum(1 for r in restaurants if str(r.get("cuisine_origin", "")).upper() == "INDIAN")
    dish_indian = sum(1 for m in dishes if str(m.get("cuisine_origin", "")).upper() == "INDIAN")
    return len(restaurants), rest_indian, len(dishes), dish_indian


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Idempotently seed DynamoDB catalog from seed_service.py")
    parser.add_argument("--region", default=os.getenv("AWS_REGION", "ap-south-1"))
    parser.add_argument("--prefix", default=os.getenv("DYNAMODB_TABLE_PREFIX", "nextgen_food_"))
    parser.add_argument("--endpoint-url", default=normalize_endpoint_url(os.getenv("DYNAMODB_ENDPOINT_URL")))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Default safe mode; zero AWS calls.")
    mode.add_argument("--apply", action="store_true", help="Insert missing restaurants & dishes to DynamoDB.")
    args = parser.parse_args(argv)
    args.region = (args.region or "ap-south-1").strip()
    args.endpoint_url = normalize_endpoint_url(args.endpoint_url)
    return args


def run_seed(
    args: argparse.Namespace,
    *,
    store: Any | None = None,
    client: Any | None = None,
    seed_file: Path = SEED_FILE,
) -> int:
    restaurants, raw_menu_items = load_seed_literals(seed_file)
    menu_items = normalize_menu_entries(raw_menu_items)
    restaurant_records, menu_records = build_seed_records(restaurants, menu_items)

    rest_indian = sum(1 for _, r in restaurant_records if str(r.get("cuisine_origin", "")).upper() == "INDIAN")
    rest_intl = len(restaurant_records) - rest_indian
    dish_indian = sum(1 for m in menu_records if str(m.get("cuisine_origin", "")).upper() == "INDIAN")
    dish_intl = len(menu_records) - dish_indian

    if not args.apply:
        print(
            f"[DRY-RUN] Parsed & validated {len(restaurant_records)} restaurants "
            f"({rest_indian} Indian / {rest_intl} International) and {len(menu_records)} dishes "
            f"({dish_indian} Indian / {dish_intl} International) directly from seed_service.py."
        )
        print(f"[DRY-RUN] Target region={args.region}, prefix={args.prefix!r}, endpoint={args.endpoint_url or 'AWS'}")
        print("[DRY-RUN] Insert mode: idempotent insert-only-missing (existing records skipped, zero overwrites).")
        print("[DRY-RUN] No AWS API calls made. Estimated cost: Rs. 0 / $0.00.")
        return 0

    if store is None:
        from dynamodb_adapter import Boto3DynamoDBStore

        store = Boto3DynamoDBStore(
            region_name=args.region,
            table_prefix=args.prefix,
            endpoint_url=args.endpoint_url,
            client=client,
        )

    schema_client = client
    if schema_client is None and hasattr(store, "_get_client"):
        schema_client = store._get_client()

    if schema_client is not None:
        schema_errors = validate_live_catalog_schemas(schema_client, args.prefix)
        if schema_errors:
            print("ERROR: Pre-flight DynamoDB schema check failed. Aborting before any writes:", file=sys.stderr)
            for err in schema_errors:
                print(f"  - {err}", file=sys.stderr)
            return 1

    before_r, before_ri, before_m, before_mi = _count_catalog(store)
    print(
        f"[APPLY] Existing catalog before seed: "
        f"{before_r} restaurants ({before_ri} Indian / {before_r - before_ri} Intl), "
        f"{before_m} dishes ({before_mi} Indian / {before_m - before_mi} Intl)."
    )

    restaurants_inserted = 0
    restaurants_skipped = 0
    for _key, record in restaurant_records:
        existing = store.get_restaurant(record["restaurant_id"])
        if existing is not None:
            restaurants_skipped += 1
            continue
        existing_owner = store.get_restaurant_by_owner(record["owner_id"])
        if existing_owner is not None:
            print(
                f"  SKIP restaurant {record['restaurant_id']}: owner_id {record['owner_id']} "
                f"already assigned to {existing_owner.get('restaurant_id')}."
            )
            restaurants_skipped += 1
            continue
        # Ensure we never pass unexpected placeholder keys like 'None'
        if any(str(k).strip().lower() in {"", "none", "null"} for k in record.keys()):
            raise ValueError(f"Refusing to write invalid key name in restaurant record: {record['restaurant_id']}")
        inserted = _put_if_absent(
            store,
            "_restaurants",
            record,
            key_name="restaurant_id",
            fallback_put=store.put_restaurant,
        )
        if inserted:
            restaurants_inserted += 1
        else:
            restaurants_skipped += 1

    menu_inserted = 0
    menu_skipped = 0
    for record in menu_records:
        existing_item = store.get_menu_item(record["restaurant_id"], record["food_item_id"])
        if existing_item is not None:
            menu_skipped += 1
            continue
        if any(str(k).strip().lower() in {"", "none", "null"} for k in record.keys()):
            raise ValueError(
                f"Refusing to write invalid key name in menu record: {record['restaurant_id']}/{record['food_item_id']}"
            )
        inserted = _put_if_absent(
            store,
            "_menus",
            record,
            key_name="food_item_id",
            fallback_put=store.put_menu_item,
        )
        if inserted:
            menu_inserted += 1
        else:
            menu_skipped += 1

    after_r, after_ri, after_m, after_mi = _count_catalog(store)
    print(
        f"[APPLY] Restaurants: {restaurants_inserted} inserted, {restaurants_skipped} skipped. "
        f"Menu items: {menu_inserted} inserted, {menu_skipped} skipped."
    )
    print(
        f"[APPLY] Catalog after seed: "
        f"{after_r} restaurants ({after_ri} Indian / {after_r - after_ri} Intl), "
        f"{after_m} dishes ({after_mi} Indian / {after_m - after_mi} Intl)."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    return run_seed(parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
