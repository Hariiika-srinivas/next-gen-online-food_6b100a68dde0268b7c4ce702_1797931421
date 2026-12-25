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

from dynamodb_adapter import normalize_endpoint_url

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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed DynamoDB catalog from seed_service.py")
    parser.add_argument("--region", default=os.getenv("AWS_REGION", "ap-south-1"))
    parser.add_argument("--prefix", default=os.getenv("DYNAMODB_TABLE_PREFIX", "nextgen_food_"))
    parser.add_argument("--endpoint-url", default=normalize_endpoint_url(os.getenv("DYNAMODB_ENDPOINT_URL")))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Default safe mode; zero AWS calls.")
    mode.add_argument("--apply", action="store_true", help="Write restaurants & dishes to DynamoDB.")
    args = parser.parse_args(argv)
    args.region = (args.region or "ap-south-1").strip()
    args.endpoint_url = normalize_endpoint_url(args.endpoint_url)
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    restaurants, raw_menu_items = load_seed_literals()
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
            menu_items.append(entry)

    indian = sum(1 for m in menu_items if str(m.get("cuisine_origin", "INDIAN")).upper() == "INDIAN")
    intl = len(menu_items) - indian

    if not args.apply:
        print(
            f"[DRY-RUN] Parsed {len(restaurants)} restaurants and {len(menu_items)} dishes "
            f"({indian} Indian / {intl} International) directly from seed_service.py."
        )
        print(f"[DRY-RUN] Target region={args.region}, prefix={args.prefix!r}, endpoint={args.endpoint_url or 'AWS'}")
        print("[DRY-RUN] No AWS API calls made. Estimated cost: Rs. 0 / $0.00.")
        return 0

    from dynamodb_adapter import Boto3DynamoDBStore

    store = Boto3DynamoDBStore(
        region_name=args.region,
        table_prefix=args.prefix,
        endpoint_url=args.endpoint_url,
    )
    rest_ids: dict[str, str] = {}
    for entry in restaurants:
        saved = store.put_restaurant({
            "restaurant_id": f"rst_{entry['key']}",
            "owner_id": f"usr_owner_{entry['key']}",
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
        rest_ids[entry["key"]] = saved["restaurant_id"]

    seeded_items = 0
    for idx, item in enumerate(menu_items, start=1):
        rid = rest_ids.get(str(item.get("rest_key") or item.get("restaurant_key")))
        if not rid:
            continue
        store.put_menu_item({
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
        seeded_items += 1

    print(f"[APPLY] Seeded {len(rest_ids)} restaurants and {seeded_items} menu items.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
