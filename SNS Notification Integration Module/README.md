# Milestone 3 — Amazon SNS Notification Integration Module

**Design:** Single Standard SNS topic (`nextgen-food-order-events`) using `MessageAttributes` (`recipientRole`, `eventType`, `orderNumber`) so subscribers can filter messages without creating unnecessary extra topics.

## Included Files
- `sns_service.py` — Unified `NotificationService` with:
  - `LocalNotificationAdapter` (default, `NOTIFICATION_BACKEND=mock`, ₹0 cost, explicitly marks `simulated: true`, `channel: "LOCAL_MOCK"`)
  - `Boto3SNSNotificationAdapter` (live AWS, `NOTIFICATION_BACKEND=sns` + `SNS_ORDER_TOPIC_ARN`, publishes structured JSON + attributes via IAM role)
  - `build_lifecycle_notifications()` covering Customer, Restaurant, and Delivery Partner events
- `setup_topics.py` — Safe dry-run-by-default single-topic creation helper.
- `test_sns.py` — Executable `unittest` suite verifying validation, event fan-out, mock adapter, and mocked Boto3 publish contract.

## Notification Matrix

| Order Event | Customer | Restaurant | Delivery Partner |
|---|---|---|---|
| `PLACED` | `ORDER_PLACED` (confirmation) | `RESTAURANT_NEW_ORDER` (action required) | — |
| `ACCEPTED` | `ORDER_ACCEPTED` | `RESTAURANT_PREPARATION_UPDATE` | — |
| `REJECTED` | `ORDER_REJECTED` | — | — |
| `CANCELLED` | `ORDER_CANCELLED` | `RESTAURANT_ORDER_CANCELLED` | — |
| `PREPARING` | `ORDER_PREPARING` | `RESTAURANT_PREPARATION_UPDATE` | — |
| `READY_FOR_PICKUP` | `ORDER_READY_FOR_PICKUP` | — | `PARTNER_NEW_ASSIGNMENT` |
| `ASSIGNED` | `DELIVERY_ASSIGNED` | — | `PARTNER_PICKUP_INFO` |
| `PICKED_UP` | `ORDER_OUT_FOR_DELIVERY` | — | `PARTNER_DELIVERY_STATUS` |
| `DELIVERED` | `ORDER_DELIVERED` | — | `PARTNER_DELIVERY_STATUS` |

## Commands
```bash
python3 setup_topics.py --dry-run
python3 -m unittest test_sns.py -v
```

## Status
- Module, lifecycle event matrix, mock adapter, and unit tests: **COMPLETED AND TESTED**
- Live AWS SNS publishing: **IMPLEMENTED BUT NOT LIVE-AWS-VERIFIED** (no AWS credentials attached; ₹0 safety rule enforced)
