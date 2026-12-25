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
from table_definitions import get_table_definitions


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize Amazon DynamoDB tables for Next-Gen Online Food Delivery Platform."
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
        help="Print table schemas without contacting AWS (default when --apply is omitted).",
    )
    mode.add_argument(
        "--apply",
        action="store_true",
        help="Actually create missing tables via Boto3.",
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


def _create_table_idempotent(client: Any, definition: dict[str, Any]) -> str:
    name = definition["TableName"]
    try:
        client.describe_table(TableName=name)
        return f"EXISTS: {name}"
    except Exception as exc:  # ResourceNotFoundException from botocore
        code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
        if code != "ResourceNotFoundException":
            raise

    client.create_table(**definition)
    waiter = client.get_waiter("table_exists")
    waiter.wait(TableName=name, WaiterConfig={"Delay": 2, "MaxAttempts": 30})
    return f"CREATED: {name}"


def run_init(args: argparse.Namespace) -> int:
    definitions = get_table_definitions(prefix=args.prefix)

    if not args.apply:
        if args.dump_json:
            print(json.dumps(definitions, indent=2))
        else:
            print(
                f"[DRY-RUN] Verified {len(definitions)} DynamoDB table definitions "
                f"(region={args.region}, prefix={args.prefix!r}, billing=PAY_PER_REQUEST)."
            )
            print("[DRY-RUN] No AWS API calls were made. Estimated cost: Rs. 0 / $0.00.")
            for d in definitions:
                keys = ", ".join(f"{k['AttributeName']}({k['KeyType']})" for k in d["KeySchema"])
                gsis = ", ".join(g["IndexName"] for g in d.get("GlobalSecondaryIndexes", []))
                print(f"  - {d['TableName']} | Keys: {keys} | GSIs: {gsis or 'none'}")
        return 0

    try:
        import boto3  # type: ignore
    except ImportError:
        print(
            "ERROR: boto3 is not installed. Run: pip install boto3",
            file=sys.stderr,
        )
        return 2

    region = (args.region or "ap-south-1").strip()
    endpoint_url = normalize_endpoint_url(args.endpoint_url)
    client_kwargs: dict[str, Any] = {"region_name": region}
    if endpoint_url is not None:
        client_kwargs["endpoint_url"] = endpoint_url

    client = boto3.client("dynamodb", **client_kwargs)
    print(
        f"[APPLY] Ensuring {len(definitions)} DynamoDB tables "
        f"(region={region}, endpoint={endpoint_url or 'AWS'})..."
    )
    for definition in definitions:
        status = _create_table_idempotent(client, definition)
        print(f"  {status}")
    return 0


def main(argv: list[str] | None = None) -> int:
    return run_init(parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
