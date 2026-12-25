# Repository Audit & Milestone Status Matrix

**Project:** Next-Gen Online Food Delivery Platform Powered by Flask and AWS EC2, DynamoDB, IAM, and SNS  
**Project Leader:** M Harika (Team of 5: M Harika, mbibimariyam5, sakshibavikatti4, likithamacherla859, marathidhanalakshmi5)  
**AWS Budget Constraint:** ₹0 / $0.00 (Strict Zero-Cost Mode — no paid AWS resources provisioned)

## Milestone Status Summary

| Milestone | Status | Live vs Simulated | Key Deliverable Folder |
|---|---|---|---|
| **Milestone 1:** Web Application Development & UI Setup | **COMPLETED AND TESTED** | Local Flask/SQLite & React preview verified (80 dishes, 15 kitchens, 0 broken images) | `Flask Backend & React UI Source Code/` |
| **Milestone 2:** DynamoDB Database Creation & Setup | **IMPLEMENTED BUT NOT LIVE-AWS-VERIFIED** | Schemas, GSI design, `init_tables.py`, `Boto3DynamoDBStore`, and `DynamoDBLocalMockStore` completed & unit-tested locally (`python3 -m unittest`) | `DynamoDB Database Schema Scripts/` |
| **Milestone 3:** Amazon SNS Notification Setup | **IMPLEMENTED BUT NOT LIVE-AWS-VERIFIED** | `sns_service.py`, `setup_topics.py`, `LocalNotificationAdapter`, `Boto3SNSNotificationAdapter`, and `/api/notifications` wired into order lifecycle; unit-tested + E2E verified locally (explicitly labeled `simulated: true`) | `SNS Notification Integration Module/` |
| **Milestone 4:** IAM Role Setup & EC2 Configuration | **IMPLEMENTED BUT NOT LIVE-AWS-VERIFIED** | Least-privilege `ec2-trust-policy.json`, `delivery-ec2-app-policy.json` (`FoodDeliveryEC2Role`), `security-group-rules.json`, and Ubuntu setup guide verified | `IAM Policies & EC2 Provisioning Guide/` |
| **Milestone 5:** Deployment Using EC2 | **REQUIRES USER ACTION** | `gunicorn.conf.py`, `nextgen-food.service`, `nginx.nextgen-food.conf`, and `deploy.sh` ready; live EC2 NOT launched to honor ₹0 budget without account billing verification | `Deployed Production App on AWS EC2/` |
| **Milestone 6:** Testing, Git Submission & Review | **COMPLETED AND TESTED** *(Git push & demo video require user action)* | E2E workflow tested against live server, Python stdlib unit tests passing, React TS lint + production build passing, docs & PDF report ready | `Project Report, Demo Video & GitHub Repository/` |

## Audit Findings (Preserved vs Added)
- **Preserved intact:** Existing folder structure, all 80 dishes (64 Indian / 16 International), 15 kitchens, all 87 original food images in `public/images/` and `src/assets/images/`, Tailwind CSS editorial UI, `Asia/Kolkata` time-aware availability logic, JWT auth with revocation, PBKDF2/scrypt password hashing, and existing `pytest` test files.
- **Added cleanly:**
  - Milestone 2 DynamoDB schema scripts, on-demand billing (`PAY_PER_REQUEST`), GSI-backed `Boto3DynamoDBStore`, `DynamoDBLocalMockStore`, and unit tests.
  - Milestone 3 SNS notification module, single-topic filter-policy helper, `LocalNotificationAdapter` / `Boto3SNSNotificationAdapter`, Flask `Notification` model, role-scoped `/api/notifications` and `/api/orders/:id/notifications`, and customer cancellation endpoint (`POST /api/orders/:id/cancel`) mirrored in both Flask and `server.ts`.
  - Subtle Order Detail notification log & cancel action in `OrderDetailPage.tsx` (matching existing UI tokens).
  - Milestone 4 IAM policies (`FoodDeliveryEC2Role`), security group specification, and zero-cost verification checklist.
  - Milestone 5 Gunicorn (`127.0.0.1:5000`), systemd unit, Nginx reverse proxy config, and `deploy.sh`.
  - Milestone 6 API docs, project report, demo video checklist, and `FINAL_PROJECT_REPORT.pdf`.
- **Honest environment notes:**
  - This sandbox has Node.js 22.24.0 and Python 3.11.2 stdlib (`unittest`), without `pip`/`pytest`/`flask`/`boto3` or a `.git` folder or AWS credentials.
  - Therefore, Python unit tests were run with `python3 -m unittest`, React was checked with `npm run lint` + `npm run build`, and full E2E API lifecycle tests were executed against the live preview server on port 3000.
  - Final `git status` / `git commit` / `git push` must be performed from your local clone linked to GitHub.
