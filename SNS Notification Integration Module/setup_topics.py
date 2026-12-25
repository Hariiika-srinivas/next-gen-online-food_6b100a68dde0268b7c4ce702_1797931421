"""Zero-Cost-Safe Amazon SNS Topic Provisioning Helper (Milestone 3).

Creates a single standard SNS topic (nextgen-food-order-events) with MessageAttributes
for filtering by recipientRole (CUSTOMER, RESTAURANT, DELIVERY_PARTNER) to avoid
unnecessary topic proliferation and stay within AWS SNS Free Tier limits.

Usage:
    python3 setup_topics.py --dry-run
    python3 setup_topics.py --apply --region ap-south-1
"""

from __future__ import annotations

import argparse
import os
import sys

DEFAULT_TOPIC_NAME = "nextgen-food-order-events"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create Amazon SNS order events topic.")
    parser.add_argument("--name", default=os.getenv("SNS_TOPIC_NAME", DEFAULT_TOPIC_NAME))
    parser.add_argument("--region", default=os.getenv("AWS_REGION", "ap-south-1"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Default safe mode; no AWS calls.")
    mode.add_argument("--apply", action="store_true", help="Create the SNS topic via Boto3.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.apply:
        print(f"[DRY-RUN] Would ensure single Standard SNS topic: {args.name} (region={args.region})")
        print("[DRY-RUN] Uses MessageAttributes (recipientRole, eventType) for filter-policy routing.")
        print("[DRY-RUN] No AWS calls made. Estimated cost: Rs. 0 / $0.00.")
        print("  Recommended filter policies:")
        print('    - Customer subscriber:         {"recipientRole": ["CUSTOMER"]}')
        print('    - Restaurant subscriber:       {"recipientRole": ["RESTAURANT"]}')
        print('    - Delivery partner subscriber: {"recipientRole": ["DELIVERY_PARTNER"]}')
        return 0

    try:
        import boto3  # type: ignore
    except ImportError:
        print("ERROR: boto3 is not installed. Run: pip install boto3", file=sys.stderr)
        return 2

    sns = boto3.client("sns", region_name=args.region)
    resp = sns.create_topic(
        Name=args.name,
        Attributes={"DisplayName": "NextGenFood"},
        Tags=[
            {"Key": "Project", "Value": "NextGenOnlineFood"},
            {"Key": "CostBudget", "Value": "ZeroCostAcademic"},
        ],
    )
    print(f"SNS_ORDER_TOPIC_ARN={resp['TopicArn']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
