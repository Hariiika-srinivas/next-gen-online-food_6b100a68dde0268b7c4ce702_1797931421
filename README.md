# Next-Gen Online Food Delivery Platform

**SkillWallet Milestone 1 — Web Application Development and UI Setup**

- **Project Leader:** M Harika (Team Size: 5)
- **Repository:** `Hariiika-srinivas/next-gen-online-food_6b100a68dde0268b7c4ce702_1797931421`
- **Completed Scope:** Task 1.1 (Core Flask Application Setup) and Task 1.2 (React Frontend UI Development)
- **Not Yet Implemented (Future Milestones):** DynamoDB tables & Boto3 integration (M2), AWS SNS notifications (M3), IAM/EC2 security policies (M4), Gunicorn + Nginx EC2 deployment (M5), final review docs (M6).

## Local Development (Flask + SQLite + React)

### 1. Backend (Python 3.12 + Flask + SQLite)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

Flask starts on `http://127.0.0.1:5000`. Verify health at `GET http://127.0.0.1:5000/api/health`.

Run automated backend tests:

```bash
cd backend
pytest -v
```

### 2. Frontend (React + Vite + Tailwind CSS)

```bash
npm install
# Add VITE_API_PROXY_TARGET=http://127.0.0.1:5000 to .env.local to proxy directly to Flask
npm run dev
```

Frontend runs on `http://localhost:3000`.

## Preview Mode (AI Studio Sandbox)

AI Studio runs a Node.js 22 container without `pip`/`ensurepip`, so `server.ts` provides a matching REST API backed by `node:sqlite` (`backend/instance/preview_nextgen_food.db`) mirroring the exact Flask routes, schema, RBAC, password hashing (`scrypt`), JWT revocation, and order lifecycle so the UI works interactively in preview.

## Demo Accounts (`SEED_DEMO_DATA=true`, non-production only)

Default local dev password (`DEMO_USER_PASSWORD`): `DemoPass@2026` (override in gitignored `backend/.env`)

- **Catalogue Distribution:** 15 kitchens (10 Indian / 5 International) · 64 dishes (48 Indian / 16 International — 75% / 25%), priced in **INR (₹)** with ₹39 delivery fee (free at ₹399+) and 5% GST.
- **Customer:** `customer@demo.local`
- **Primary Restaurant Owner (Punjab Dhaba — North Indian):** `restaurant@demo.local`
- **Additional Indian Kitchen Owners:** `delhi@demo.local`, `bangalore@demo.local`, `udupi@demo.local`, `hyderabad@demo.local`, `chennai@demo.local`, `kerala@demo.local`, `kolkata@demo.local`, `mumbai@demo.local`, `gujarat@demo.local`
- **International Kitchen Owners:** `seoul@demo.local`, `tokyo@demo.local`, `beijing@demo.local`, `forno@demo.local`, `mexican@demo.local`
- **Delivery Partner:** `delivery@demo.local`

## Evidence Checklists

See `evidence/milestone-1/task-1.1/README.md` and `evidence/milestone-1/task-1.2/README.md` for manual screenshot capture steps and SkillWallet submission descriptions.