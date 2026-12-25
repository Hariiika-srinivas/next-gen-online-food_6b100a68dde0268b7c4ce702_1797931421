# Demo Video Recording Plan & Checklist (5–7 Minutes)

**Team Size:** 5 members (M Harika — leader, mbibimariyam5, sakshibavikatti4, likithamacherla859, marathidhanalakshmi5)

Do **not** claim simulated local adapters are live AWS deployments during the recording. Clearly state: *"DynamoDB and SNS integrations are built with Boto3 adapters and demonstrated locally using the zero-cost mock adapters; IAM policies and EC2 deployment configs are ready for deployment."*

## Segment Plan

1. **0:00–0:45 — Introduction & Architecture (M Harika)**
   - Show project title, GitHub repository, and architecture diagram (React → Nginx → Gunicorn → Flask → DynamoDB / SNS + IAM `FoodDeliveryEC2Role`).
2. **0:45–2:00 — Customer Experience & Catalogue (Member 2)**
   - Open landing page and `/customer`.
   - Show 80 dishes (80% Indian across North, South, East, West + 20% International), INR pricing, search, veg/non-veg filters, and time-aware availability (`Asia/Kolkata`).
   - Add items to cart, open cart drawer, verify subtotal/GST (5%)/delivery fee (free ≥ ₹399), place order using `customer@demo.local`.
3. **2:00–3:15 — Restaurant Dashboard Workflow (Member 3)**
   - Sign in as `restaurant@demo.local`.
   - Show incoming order, transition `PLACED → ACCEPTED → PREPARING → READY_FOR_PICKUP`.
   - Show menu CRUD and operating hours.
4. **3:15–4:15 — Delivery Partner Workflow & Live Notifications (Member 4)**
   - Sign in as `delivery@demo.local`.
   - Accept ready order, mark `PICKED_UP`, mark `DELIVERED`.
   - Re-open `/orders/:id` as customer to show timeline + `Order Notifications` log clearly tagged `Local Mock Adapter (SNS-ready)`.
5. **4:15–5:30 — AWS Artifacts, Zero-Cost Verification & Tests (Member 5)**
   - Show `DynamoDB Database Schema Scripts/init_tables.py --dry-run`.
   - Show `SNS Notification Integration Module/setup_topics.py --dry-run`.
   - Show `IAM Policies & EC2 Provisioning Guide/delivery-ec2-app-policy.json` (least privilege) and `Deployed Production App on AWS EC2/nginx.nextgen-food.conf`.
   - Run `python3 -m unittest` tests and `npm run build` in terminal.
6. **5:30–6:00 — Wrap-Up & Honest Limitations (M Harika)**
   - Summarize completed milestones, ₹0 AWS budget compliance, and next steps if deploying to a Free Tier EC2 account.
