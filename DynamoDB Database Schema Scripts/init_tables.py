"""Zero-Cost-Safe DynamoDB Table Initialization Script (Milestone 2).

Usage:
    # Dry-run (default — prints schemas, makes ZERO AWS calls, cost = ₹0):
    python init_tables.py --dry-run

    # Live AWS DynamoDB (requires explicit --apply flag + verified AWS credentials/role):
    python init_tables.py --apply --region ap-south-1 --prefix nextgen_food_

    # DynamoDB Local endpoint (optional Docker/Java local instance):
    python init_tables.py --apply --endpoint-url http://localhost:8000
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

from dynamodb_adapter import normalize_endpoint_url
from table_definitions import (
    compare_compatibility_schema,
    get_compatibility_table_definitions,
    get_table_definitions,
    validate_all_table_definitions,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize or verify Amazon DynamoDB tables for Next-Gen Online Food Delivery Platform."
    )
    parser.add_argument(
        "--prefix",
        default=os.getenv("DYNAMODB_TABLE_PREFIX", "nextgen_food_"),
        help="Table name prefix (default: DYNAMODB_TABLE_PREFIX or nextgen_food_)",
    )
    parser.add_argument(
        "--region",
        default=os.getenv("AWS_REGION", "ap-south-1"),
        help="AWS region (default: AWS_REGION or ap-south-1)",
    )
    parser.add_argument(
        "--endpoint-url",
        default=normalize_endpoint_url(os.getenv("DYNAMODB_ENDPOINT_URL")),
        help="Optional DynamoDB Local endpoint URL (empty, NONE, or null uses AWS directly)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and print table schemas without contacting AWS (default).",
    )
    mode.add_argument(
        "--verify-only",
        action="store_true",
        help="Read-only DescribeTable audit of all 7 live tables (no create/modify/delete calls).",
    )
    mode.add_argument(
        "--apply",
        action="store_true",
        help="Validate schemas and create missing tables via Boto3 (never deletes/modifies existing tables).",
    )
    parser.add_argument(
        "--dump-json",
        action="store_true",
        help="Output machine-readable JSON definitions during dry-run.",
    )
    args = parser.parse_args(argv)
    args.region = (args.region or "ap-south-1").strip()
    args.endpoint_url = normalize_endpoint_url(args.endpoint_url)
    return args


def _build_dynamodb_client(region: str, endpoint_url: str | None) -> Any:
    import boto3  # type: ignore

    client_kwargs: dict[str, Any] = {"region_name": region}
    if endpoint_url is not None:
        client_kwargs["endpoint_url"] = endpoint_url
    return boto3.client("dynamodb", **client_kwargs)


def _format_key_schema(key_schema: list[dict[str, Any]] | None) -> str:
    return ", ".join(
        f"{k.get('AttributeName')}({k.get('KeyType')})"
        for k in (key_schema or [])
    ) or "not returned"


def _create_table_idempotent(
    client: Any,
    definition: dict[str, Any],
    compat_definition: dict[str, Any] | None = None,
) -> tuple[str, list[str]]:
    name = definition["TableName"]
    try:
        desc = client.describe_table(TableName=name)
        live_table = (desc or {}).get("Table") or {}
        target = compat_definition or definition
        mismatches, notes = compare_compatibility_schema(target, live_table)
        if mismatches:
            return f"SCHEMA_MISMATCH: {name}", mismatches
        if notes:
            return f"EXISTS (compat schema OK): {name}", []
        return f"EXISTS (schema OK): {name}", []
    except Exception as exc:  # ResourceNotFoundException from botocore
        code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
        if code != "ResourceNotFoundException":
            raise

    client.create_table(**definition)
    waiter = client.get_waiter("table_exists")
    waiter.wait(TableName=name, WaiterConfig={"Delay": 2, "MaxAttempts": 30})
    return f"CREATED: {name}", []


def _verify_live_tables(client: Any, compat_definitions: list[dict[str, Any]]) -> int:
    print(
        f"[VERIFY-ONLY] Auditing {len(compat_definitions)} live DynamoDB tables "
        "(read-only DescribeTable, production compatibility manifest)..."
    )
    failed = 0
    total_notes = 0
    for definition in compat_definitions:
        name = definition["TableName"]
        try:
            desc = client.describe_table(TableName=name)
            live_table = (desc or {}).get("Table") or {}
            status = live_table.get("TableStatus", "UNKNOWN")
            item_count = live_table.get("ItemCount", "?")
            live_keys = _format_key_schema(live_table.get("KeySchema"))
            live_gsis = ", ".join(
                f"{g.get('IndexName', '?')}[{_format_key_schema(g.get('KeySchema'))}]"
                for g in (live_table.get("GlobalSecondaryIndexes") or [])
            ) or "none"
            mismatches, notes = compare_compatibility_schema(definition, live_table)
            total_notes += len(notes)
            if mismatches:
                failed += 1
                print(
                    f"  SCHEMA_MISMATCH: {name} | Status={status} | ApproxItems={item_count} "
                    f"| LiveKeys=[{live_keys}] | LiveGSIs=[{live_gsis}]"
                )
                for msg in mismatches:
                    print(f"    -> MISMATCH: {msg}")
            else:
                tag = "COMPATIBLE" if notes else "OK"
                print(
                    f"  {tag}: {name} | Status={status} | ApproxItems={item_count} "
                    f"| LiveKeys=[{live_keys}] | LiveGSIs=[{live_gsis}]"
                )
            for note in notes:
                print(f"    -> NOTE: {note}")
        except Exception as exc:
            code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
            failed += 1
            if code == "ResourceNotFoundException":
                print(f"  MISSING: {name}")
            else:
                print(f"  ERROR: {name} | {code or type(exc).__name__}: {exc}")
    if failed:
        print(f"[VERIFY-ONLY] FAILED: {failed} table(s) missing, unreadable, or incompatible.")
        return 1
    print(
        f"[VERIFY-ONLY] PASSED: All {len(compat_definitions)} live tables are compatible "
        f"({total_notes} compatibility note(s))."
    )
    return 0


def run_init(args: argparse.Namespace, *, client: Any | None = None) -> int:
    definitions = get_table_definitions(prefix=args.prefix)
    compat_definitions = get_compatibility_table_definitions(prefix=args.prefix)
    compat_map = {d["TableName"]: d for d in compat_definitions}
    validation_errors = validate_all_table_definitions(definitions)
    if validation_errors:
        print("ERROR: Canonical DynamoDB table definitions failed validation:", file=sys.stderr)
        for err in validation_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    if not args.apply and not getattr(args, "verify_only", False):
        if args.dump_json:
            print(json.dumps(definitions, indent=2))
        else:
            print(
                f"[DRY-RUN] Verified {len(definitions)} DynamoDB table definitions "
                f"(region={args.region}, prefix={args.prefix!r}, billing=PAY_PER_REQUEST)."
            )
            print("[DRY-RUN] No AWS API calls were made. Estimated cost: Rs. 0 / $0.00.")
            for d in definitions:
                keys = _format_key_schema(d["KeySchema"])
                gsis = ", ".join(g["IndexName"] for g in d.get("GlobalSecondaryIndexes", []))
                print(f"  - {d['TableName']} | Keys: {keys} | GSIs: {gsis or 'none'}")
        return 0

    if client is None:
        try:
            region = (args.region or "ap-south-1").strip()
            endpoint_url = normalize_endpoint_url(args.endpoint_url)
            client = _build_dynamodb_client(region, endpoint_url)
        except ImportError:
            print(
                "ERROR: boto3 is not installed. Run: pip install boto3",
                file=sys.stderr,
            )
            return 2

    if getattr(args, "verify_only", False):
        return _verify_live_tables(client, compat_definitions)

    region = (args.region or "ap-south-1").strip()
    endpoint_url = normalize_endpoint_url(args.endpoint_url)
    print(
        f"[APPLY] Ensuring {len(definitions)} DynamoDB tables "
        f"(region={region}, endpoint={endpoint_url or 'AWS'})..."
    )
    mismatched_tables = 0
    for definition in definitions:
        status, mismatches = _create_table_idempotent(
            client, definition, compat_map.get(definition["TableName"])
        )
        print(f"  {status}")
        if mismatches:
            mismatched_tables += 1
            for msg in mismatches:
                print(f"    -> {msg}", file=sys.stderr)
    if mismatched_tables:
        print(
            f"ERROR: {mismatched_tables} existing table(s) have schema drift. "
            "No existing tables were modified or deleted.",
            file=sys.stderr,
        )
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    return run_init(parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
