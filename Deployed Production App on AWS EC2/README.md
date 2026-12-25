# Milestone 5 — Deployed Production App on AWS EC2

## Live Deployment Status
**Status: IMPLEMENTED BUT NOT LIVE-AWS-VERIFIED (REQUIRES USER ACTION)**

Per the strict **₹0 / $0.00 AWS budget requirement**, no EC2 instance has been provisioned from this workspace, and no public IP address is claimed or fabricated.

All production configs, systemd units, Nginx reverse proxy rules, and the idempotent deployment script are ready to run on your Ubuntu EC2 instance once you verify Free Tier / zero-cost eligibility in your AWS Billing Console.

---

## Target Production Architecture

```text
User Browser
    |
    v  (HTTP :80 / HTTPS :443)
Nginx Reverse Proxy
    |----> /          -> React 19 production build (frontend/dist)
    |----> /images/   -> Static regional & studio dish photography
    |----> /api/      -> Gunicorn WSGI (127.0.0.1:5000, loopback only)
                             |
                             v
                     Flask Application Factory
                         |            |
                         v            v
                Amazon DynamoDB   Amazon SNS
             (via FoodDeliveryEC2Role IAM Instance Profile)
```

---

## Included Files
- `gunicorn.conf.py` — Production WSGI config bound strictly to `127.0.0.1:5000` (2 sync workers, log rotation paths).
- `nextgen-food.service` — Hardened systemd unit (`NoNewPrivileges=true`, `PrivateTmp=true`, `Restart=on-failure`).
- `nginx.nextgen-food.conf` — Nginx config serving `frontend/dist/`, caching `/images/`, SPA fallback, and proxying `/api/` to Gunicorn.
- `deploy.sh` — Idempotent script to install dependencies, build React, enable services, and verify `GET /api/health`.

---

## Deployment Checklist (Run on Ubuntu EC2 in `ap-south-1`)
1. Clone your GitHub repo to `/opt/nextgen-food`.
2. Ensure your existing **`FoodDeliveryEC2Role`** IAM role has the customer-managed policy **`FoodDeliveryEC2AppPolicy`** (from `IAM Policies & EC2 Provisioning Guide/FoodDeliveryEC2AppPolicy.json`) attached, and select **`FoodDeliveryEC2Role`** as the EC2 IAM instance profile (with IMDSv2 required).
3. Create `Flask Backend & React UI Source Code/backend/.env` with **real** server-side values (never commit `.env`):
   - `FLASK_ENV=production`
   - `SECRET_KEY=<generate with: python3 -c "import secrets; print(secrets.token_hex(32))">`
   - `JWT_SECRET_KEY=<generate with: python3 -c "import secrets; print(secrets.token_hex(32))">`
   - `SEED_DEMO_DATA=false`
   - `CORS_ORIGINS=http://<EC2_PUBLIC_IP_OR_DOMAIN>`
   - `AWS_REGION=ap-south-1`
   - `DATA_BACKEND=dynamodb` *(strictly required in production — SQLite and mock fallbacks are disabled)*
   - `DYNAMODB_TABLE_PREFIX=nextgen_food_`
   - `DYNAMODB_ENDPOINT_URL=` *(keep empty — empty, `NONE`, or `null` omits `endpoint_url` for real AWS DynamoDB via EC2 IAM role `FoodDeliveryEC2Role`)*
   - `NOTIFICATION_BACKEND=sns` *(or `mock` until an SNS subscriber confirms email/SMS)*
   - `SNS_TOPIC_NAME=nextgen-food-order-events`
   - `SNS_ORDER_TOPIC_ARN=arn:aws:sns:ap-south-1:469785781793:nextgen-food-order-events` *(0 subscriptions currently exist — confirm an email subscription before expecting delivery)*
4. Ensure all 7 DynamoDB tables exist in `ap-south-1` (`nextgen_food_users`, `nextgen_food_restaurants`, `nextgen_food_menus`, `nextgen_food_orders`, `nextgen_food_delivery`, `nextgen_food_revoked_tokens`, `nextgen_food_notifications`). The Flask app validates table access on startup via `DescribeTable` and never creates or deletes tables automatically.
5. Run:
   ```bash
   chmod +x "/opt/nextgen-food/Deployed Production App on AWS EC2/deploy.sh"
   "/opt/nextgen-food/Deployed Production App on AWS EC2/deploy.sh"
   ```
5. Verify in browser: `http://<EC2_PUBLIC_IP>/` and `http://<EC2_PUBLIC_IP>/api/health`.
6. **Teardown after mentor demo**: Stop & terminate the EC2 instance promptly so Free Plan credits are preserved.

---

## Operations & Troubleshooting
- **View API logs:** `sudo journalctl -u nextgen-food -f` or `tail -f /var/log/nextgen-food/error.log`
- **Restart API:** `sudo systemctl restart nextgen-food`
- **Validate Nginx:** `sudo nginx -t && sudo systemctl reload nginx`
- **Optional HTTPS (when you have a domain):** `sudo apt install certbot python3-certbot-nginx && sudo certbot --nginx -d your-domain.example`
