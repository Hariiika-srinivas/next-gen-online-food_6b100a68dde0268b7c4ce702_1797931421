# Milestone 4 — IAM Policies & EC2 Provisioning Guide

## 1. Existing IAM Role (DO NOT Create a Duplicate Role)

You have already created this IAM role manually:
- **Role Name:** **`FoodDeliveryEC2Role`**
- **Trusted Entity:** `ec2.amazonaws.com` (see `ec2-trust-policy.json`)
- **Current Permissions:** None attached yet

**Important:**
- Do **NOT** create a new IAM role.
- Do **NOT** use `DeliveryEC2Role`.
- Do **NOT** attach `AdministratorAccess`, `AmazonDynamoDBFullAccess`, or `AmazonSNSFullAccess`.
- Replace `<AWS_ACCOUNT_ID>` with your real 12-digit AWS account ID **only inside the AWS Console** (or in a temporary `/tmp/` copy — never commit real account IDs or ARNs if you prefer keeping the repo generic).

---

## 2. Least-Privilege Policy Rationale (`delivery-ec2-app-policy.json`)

| Statement Sid | Actions | Resource Scope | Why Required |
|---|---|---|---|
| `DynamoDBAppTablesExactLeastPrivilege` | `GetItem`, `PutItem`, `UpdateItem`, `DeleteItem`, `Query`, `DescribeTable` | Exact 7 `nextgen_food_*` table ARNs + their `/index/*` ARNs (no wildcard table names) | Item CRUD, GSI `Query` lookups, and startup table verification in `dynamodb_adapter.py`. **No `Scan`, no `BatchGetItem`, no `DeleteTable`.** |
| `SNSPublishOrderEventsTopicOnly` | `sns:Publish` | `arn:aws:sns:ap-south-1:<AWS_ACCOUNT_ID>:nextgen-food-order-events` | Publish order confirmation and status updates via `sns_service.py`. |

No AWS access keys (`AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`) are stored in code or on EC2. Boto3 retrieves short-lived credentials automatically from IMDSv2 via `FoodDeliveryEC2Role`.

---

## 3. Attach Policy to `FoodDeliveryEC2Role` (AWS Console — Recommended)

1. Open **AWS Console → IAM → Roles → `FoodDeliveryEC2Role`**.
2. Go to the **Permissions** tab → **Add permissions** → **Create inline policy**.
3. Switch to the **JSON** tab and paste the contents of `delivery-ec2-app-policy.json`.
4. Replace every `<AWS_ACCOUNT_ID>` with your 12-digit AWS Account ID (visible in the top-right account menu).
5. Confirm region is **`ap-south-1`** (if you use a different region, update `ap-south-1` consistently in both the policy and `AWS_REGION`).
6. Name the inline policy **`NextGenFoodLeastPrivilegePolicy`** and click **Create policy**.

### Optional AWS CLI Verification / Instance Profile Check
If you created `FoodDeliveryEC2Role` in the **AWS IAM Console**, AWS automatically created an instance profile with the same name (`FoodDeliveryEC2Role`). Verify with:

```bash
# Check trust policy & attached inline policy
aws iam get-role --role-name FoodDeliveryEC2Role
aws iam list-instance-profiles-for-role --role-name FoodDeliveryEC2Role

# Only if list-instance-profiles-for-role returns empty (e.g., role created via CLI):
aws iam create-instance-profile --instance-profile-name FoodDeliveryEC2Role
aws iam add-role-to-instance-profile \
  --instance-profile-name FoodDeliveryEC2Role \
  --role-name FoodDeliveryEC2Role
```

### Attach to EC2 (When You Decide to Launch)
- **EC2 → Launch Instance → Advanced Details → IAM instance profile:** select **`FoodDeliveryEC2Role`**.
- **Metadata version:** select **V2 only (token required)** (IMDSv2).
- Note: An EC2 instance ARN is generated automatically by AWS **after** launch — do not attempt to create an EC2 ARN manually.

---

## 4. AWS Free Plan & Promotional Credits Verification Checklist (Check BEFORE Launching!)

Because your account is on the **AWS Free Plan with promotional credits**, verify each item in **AWS Billing & Cost Management → Free Tier / Credits** before provisioning any live resource:

- **Do NOT upgrade your account** unless you explicitly intend to accept paid charges.
- **EC2 compute:** Confirm which instance type (e.g. `t3.micro` / `t2.micro`) is eligible under your Free Plan in **`ap-south-1`** and how many credits/hours it consumes.
- **Public IPv4 address:** Check whether an in-use public IPv4 address deducts from your promotional credits or incurs hourly charges after free allowances.
- **EBS root volume:** Keep to a single small `gp3` volume (8–20 GB) with **Delete on termination** enabled.
- **Data transfer:** Check outbound data transfer allowance so demo traffic stays within free credits.
- **DynamoDB:** All 7 tables use **`PAY_PER_REQUEST`** (On-Demand) so idle capacity costs ₹0; verify per-request credit usage in `ap-south-1`.
- **SNS:** Single Standard topic (`nextgen-food-order-events`); verify free monthly publish/email/SMS allowances (avoid SMS if not free in `ap-south-1` — email/SQS subscriptions are safer for demos).
- **Avoid paid extras:** Do **NOT** create NAT Gateways, Load Balancers (ALB/NLB), Elastic IPs, custom Route 53 domains, or paid CloudWatch alarms.
- **After credits expire / after demo:** Stop and terminate the EC2 instance promptly so no charges or credit burn continue.

---

## 5. EC2 Instance & Security Group Specification
- **AMI:** Ubuntu Server 24.04 LTS (64-bit x86)
- **Region:** `ap-south-1`
- **Security Group:** Follow `security-group-rules.json`:
  - `22/tcp` SSH — restricted strictly to `<YOUR_PUBLIC_IP>/32`
  - `80/tcp` HTTP — `0.0.0.0/0` (Nginx)
  - `443/tcp` HTTPS — `0.0.0.0/0` (Nginx, if TLS configured)
  - Ports **`5000`** (Gunicorn) and **`3000`** (Vite) must remain **blocked** publicly.

## Status
- Least-privilege policy JSON, trust policy docs, SG rules, and Free Plan checklist: **COMPLETED AND TESTED** (valid JSON verified)
- Attaching policy to **`FoodDeliveryEC2Role`** & optional EC2 launch: **REQUIRES USER ACTION**
