# Final Project Report
## Next-Gen Online Food Delivery Platform Powered by Flask and AWS EC2, DynamoDB, IAM, and SNS

- **Leader:** M Harika
- **Team Members:** M Harika, mbibimariyam5, sakshibavikatti4, likithamacherla859, marathidhanalakshmi5
- **Repository:** `https://github.com/Hariiika-srinivas/next-gen-online-food_6b100a68dde0268b7c4ce702_1797931421`
- **Budget Policy:** Strict ₹0 / $0.00 AWS spend (no paid AWS resources created)

---

### 1. Problem Statement & Objectives
Traditional food delivery applications struggle with coordinating customers, restaurant kitchens, and delivery riders concurrently while keeping credentials and role permissions isolated. This platform delivers a modular, role-based web application (Flask + React/TypeScript/Tailwind CSS) architected for Amazon EC2 hosting, Amazon DynamoDB persistence, Amazon SNS lifecycle notifications, and least-privilege AWS IAM access control.

### 2. System Architecture
```text
Browser -> Nginx (:80/:443)
              |-> React 19 + TypeScript + Tailwind CSS (frontend/dist)
              |-> /images/ (87 real dish/studio photos)
              |-> /api/ -> Gunicorn (127.0.0.1:5000) -> Flask App Factory
                              |-> Auth / Customer / Restaurant / Delivery / Orders / Notifications Blueprints
                              |-> Data Layer: SQLite (local) | DynamoDBLocalMockStore | Boto3DynamoDBStore (PAY_PER_REQUEST)
                              |-> Messaging: LocalNotificationAdapter (simulated=true) | Boto3SNSNotificationAdapter (AWS SNS)
                              |-> Security: FoodDeliveryEC2Role (IMDSv2, least-privilege IAM policy)
```

> **Backend clarification:** The primary SkillWallet production backend is **Python Flask** (`Flask Backend & React UI Source Code/backend/`) served through **Gunicorn** behind **Nginx**. The root `server.ts` exists solely as a local preview adapter inside AI Studio's Node.js-only container and is **not** used in EC2 production deployment.

### 3. Bloom's Taxonomy Mapping
1. **Apply** — Flask application factory (`create_app()`), REST blueprints, JWT auth + revocation, React role dashboards.
2. **Analyze** — 7-table DynamoDB schema with composite keys and GSIs (`gsi_email`, `gsi_owner`, `gsi_customer_orders`, `gsi_restaurant_orders`, `gsi_status_orders`, `gsi_order`, `gsi_partner_deliveries`, `gsi_food_item`, `gsi_origin_category`, `gsi_recipient_role`).
3. **Apply** — Python Boto3 integration modules for DynamoDB and Amazon SNS with env-driven mock/live switching.
4. **Analyze** — Performance & cost analysis: `PAY_PER_REQUEST` eliminates idle RCU/WCU charges; GSI `Query` avoids full-table `Scan` operations.
5. **Evaluate** — Security hardening: PBKDF2/scrypt password hashing, JWT blocklist, backend-enforced RBAC and resource ownership, strict `127.0.0.1:5000` Gunicorn binding, least-privilege `FoodDeliveryEC2Role` policy.
6. **Create** — Production-ready Ubuntu EC2 package (Nginx, Gunicorn, systemd, `deploy.sh`) and verifiable E2E workflows.

### 4. Catalogue & Time-Aware Availability (Milestone 1)
- **80 dishes** across **15 kitchens**: 64 Indian (80% — North, South, East, West) and 16 International (20%).
- All prices in **INR (₹)** with server-side computation (free delivery ≥ ₹399, otherwise ₹39; GST 5%; delivery partner payout ₹45/order).
- Real dish photography (21 studio images + 66 regional dish photos), validated for missing files, duplicates, and SHA-256 uniqueness (`isClean: true`).
- Restaurant and dish operating hours evaluated in `Asia/Kolkata` timezone and re-validated on the backend during `POST /api/orders`.

### 5. DynamoDB Schema Design (Milestone 2)
All tables use `PAY_PER_REQUEST` billing to eliminate idle capacity charges:
- `nextgen_food_users` (PK: `user_id`; GSIs: `gsi_email`, `gsi_role`)
- `nextgen_food_restaurants` (PK: `restaurant_id`; GSIs: `gsi_owner`, `gsi_origin_region`)
- `nextgen_food_menus` (PK: `restaurant_id`, SK: `food_item_id`; GSIs: `gsi_food_item`, `gsi_origin_category`)
- `nextgen_food_orders` (PK: `order_id`; GSIs: `gsi_customer_orders`, `gsi_restaurant_orders`, `gsi_status_orders`)
- `nextgen_food_delivery` (PK: `delivery_id`; GSIs: `gsi_order`, `gsi_partner_deliveries`)
- `nextgen_food_revoked_tokens` (PK: `jti`)
- `nextgen_food_notifications` (PK: `order_id`, SK: `notification_id`; GSI: `gsi_recipient_role`)

### 6. Amazon SNS Notification Architecture (Milestone 3)
Uses a single Standard SNS topic (`nextgen-food-order-events`) with `MessageAttributes` (`recipientRole`, `eventType`, `orderNumber`) to support subscription filtering without creating extra topics. Lifecycle triggers cover `PLACED`, `ACCEPTED`, `REJECTED`, `CANCELLED`, `PREPARING`, `READY_FOR_PICKUP`, `ASSIGNED`, `PICKED_UP`, and `DELIVERED`. In local mode (`NOTIFICATION_BACKEND=mock`), notifications are stored locally with `channel: "LOCAL_MOCK"` and `simulated: true`.

### 7. IAM Least-Privilege & EC2 Deployment (Milestones 4 & 5)
- Uses the manually created **`FoodDeliveryEC2Role`** IAM role (trusted entity `ec2.amazonaws.com`, no duplicate role created).
- `delivery-ec2-app-policy.json` grants exact table-level CRUD/Query (`GetItem`, `PutItem`, `UpdateItem`, `DeleteItem`, `Query`, `DescribeTable` — no `Scan`, no `BatchGetItem`, no wildcard table names) scoped to the 7 application tables + their `/index/*` ARNs, plus `sns:Publish` strictly on `arn:aws:sns:ap-south-1:<AWS_ACCOUNT_ID>:nextgen-food-order-events`.
- No hardcoded AWS keys exist in code or frontend bundles.
- Security group exposes ports `80`/`443` (and `22` restricted to `<YOUR_PUBLIC_IP>/32`). Ports `5000` (Gunicorn) and `3000` (Vite) remain blocked from the internet.

### 8. Honest Live vs Simulated Disclosure & Limitations
- **Verified locally:** React TypeScript lint & production build, live preview server E2E customer/restaurant/delivery/notification/cancellation lifecycle, catalog image integrity audit (`80/80` clean), Python `unittest` suites for DynamoDB & SNS adapters, dry-run AWS provisioning scripts, and JSON validation of IAM/SG policies.
- **Not live-AWS-verified:** Live Amazon DynamoDB tables, live Amazon SNS topic publishing, IAM role creation, and live EC2 instance hosting require user AWS account credentials and Free Tier billing verification to keep costs at **₹0**.
- **Future enhancements:** Automated HTTPS via Certbot, live payment gateway integration, WebSocket real-time rider GPS tracking, and CI/CD via GitHub Actions.
