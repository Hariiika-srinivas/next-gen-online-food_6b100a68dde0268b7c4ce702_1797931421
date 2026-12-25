# Milestone 2 — DynamoDB Database Schema Scripts

**Billing Mode:** `PAY_PER_REQUEST` (On-Demand — zero idle cost; verify your account's AWS Free Tier eligibility before creating live tables).

## Included Files
- `table_definitions.py` — Canonical Boto3 schema definitions for all 5 core tables (`users`, `restaurants`, `menus`, `orders`, `delivery`) plus supporting `revoked_tokens` and `notifications` tables.
- `init_tables.py` — Idempotent, dry-run-by-default table creation script (`--dry-run` makes zero AWS calls; `--apply` creates missing tables via Boto3).
- `seed_dynamodb.py` — Dry-run-by-default loader parsing the authoritative 15 restaurants & 80 dishes directly from `backend/app/services/seed_service.py` (no duplicate dish data).
- `dynamodb_adapter.py` — Unified `FoodDeliveryStore` abstraction (all 7 tables including `notifications`) with:
  - `DynamoDBLocalMockStore` (in-memory, zero AWS credentials, ₹0 cost)
  - `Boto3DynamoDBStore` (live AWS DynamoDB using GSI `Query` operations instead of routine `Scan`)
- `test_dynamodb.py` — Executable `unittest` suite verifying table schemas, validation, uniqueness constraints, GSI queries, and Decimal conversion.

## Table Schemas & Access Patterns

| Table | Partition Key | Sort Key | Global Secondary Indexes (GSIs) | Access Pattern |
|---|---|---|---|---|
| `nextgen_food_users` | `user_id` (S) | — | `gsi_email`, `gsi_role` | Login lookup by email; list users by role |
| `nextgen_food_restaurants` | `restaurant_id` (S) | — | `gsi_owner`, `gsi_origin_region` | Owner dashboard lookup; Indian-first / region browse |
| `nextgen_food_menus` | `restaurant_id` (S) | `food_item_id` (S) | `gsi_food_item`, `gsi_origin_category` | Full kitchen menu; dish lookup; category browse |
| `nextgen_food_orders` | `order_id` (S) | — | `gsi_customer_orders`, `gsi_restaurant_orders`, `gsi_status_orders` | Customer history; restaurant queue; ready-for-pickup feed |
| `nextgen_food_delivery` | `delivery_id` (S) | — | `gsi_order`, `gsi_partner_deliveries` | Order tracking; partner assignments (prevents duplicate claim) |
| `nextgen_food_revoked_tokens` | `jti` (S) | — | — | JWT logout blocklist lookup |
| `nextgen_food_notifications` | `order_id` (S) | `notification_id` (S) | `gsi_recipient_role` | Order notification audit trail & role feeds |

## Commands
```bash
# Dry-run schema check (zero AWS calls, ₹0 cost)
python3 init_tables.py --dry-run

# Run unit tests
python3 -m unittest test_dynamodb.py -v

# Live AWS provisioning (ONLY after verifying ₹0 Free Tier eligibility)
python3 init_tables.py --apply --region ap-south-1 --prefix nextgen_food_
```

## Status
- Schema definitions, adapter layer, mock store, and unit tests: **COMPLETED AND TESTED**
- Live AWS DynamoDB table provisioning: **IMPLEMENTED BUT NOT LIVE-AWS-VERIFIED** (no AWS credentials attached in this environment; ₹0 safety rule enforced)
