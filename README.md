# Next-Gen Online Food Delivery Platform

**SkillWallet Milestone 1 — Web Application Development and UI Setup**

- **Project Leader:** M Harika (Team Size: 5)
- **Repository:** `Hariiika-srinivas/next-gen-online-food_6b100a68dde0268b7c4ce702_1797931421`
- **Source Layout:**
  - `Flask Backend & React UI Source Code/backend/` — Python Flask + Boto3 + AWS DynamoDB REST API
  - `Flask Backend & React UI Source Code/frontend/` — React 19 + TypeScript + Vite + Tailwind CSS UI

## Portable Image Handling (Windows & Spaces/`&` Safe)

All original studio photographs and regional dish photographs are served via portable public paths (`/images/studio/*.jpg` and `/images/dishes/*.jpg`) using `import.meta.env.BASE_URL`, avoiding Vite `/@fs/C:/...` realpath mismatches on Windows `SUBST` drives (e.g., `R:\frontend`) and directories containing spaces or `&`. Original studio files remain preserved in `frontend/src/assets/images/` as well.

## Local Development in VS Code (Windows PowerShell)

No `SUBST` drive is required. You can run directly from the cloned repository folder (or from `R:\backend` and `R:\frontend` if you prefer).

### 1. Backend (Python 3.12 + Flask + AWS DynamoDB / Local Mock)

```powershell
Set-Location ".\Flask Backend & React UI Source Code\backend"
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# For local development without AWS credentials, set DATA_BACKEND=mock in .env.
# In production on EC2, DATA_BACKEND=dynamodb is strictly required (no SQLite or mock fallback).
python run.py
```

Flask starts on `http://127.0.0.1:5000`. Verify health at:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
```

Run automated backend tests:

```powershell
Set-Location ".\Flask Backend & React UI Source Code\backend"
.\.venv\Scripts\Activate.ps1
pytest -v
```

### 2. Frontend (React + Vite + Tailwind CSS)

Open a **second** PowerShell terminal:

```powershell
Set-Location ".\Flask Backend & React UI Source Code\frontend"
npm install
if (-not (Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm run dev
```

Frontend starts on `http://localhost:3000` and proxies `/api` requests to `http://127.0.0.1:5000` via `VITE_API_PROXY_TARGET`.

Verify TypeScript and production build:

```powershell
npm run lint
npm run build
```

### 3. Catalogue & Image Validation

From `Flask Backend & React UI Source Code\backend`:

```powershell
python app\services\catalog_validator.py
```

Checks all 80 menu items and 15 restaurants for missing files, `/@fs/` or machine-specific paths, unmapped keys, duplicates (URL + SHA-256), bad extensions, and corrupt image headers.

## Catalogue Summary

- **80 dishes total:** 64 Indian (80%) / 16 International (20%) across 15 kitchens (10 Indian / 5 International), priced in **INR (₹)**.
- **Indian regions:** North Indian, South Indian, East Indian, West Indian.
- **Categories:** Beverages (3), Biryani (2), Breads (5), Curries (8), Desserts (7), International (5), Noodles (2), Pizza (1), Rice & Bowls (7), Snacks (8), Street Food (21), **Thalis (3 — including North Indian Punjabi Thali)**, Tiffin & Dosas (8).
- **Real food photography:** 21 studio images in `public/images/studio/` + 66 regional dish photos in `public/images/dishes/` (0 SVGs, 0 broken images).

## Environment Files (Separate & Gitignored)

- **Backend:** `Flask Backend & React UI Source Code/backend/.env` (copy from `backend/.env.example`)
  - Keys: `FLASK_ENV`, `PORT`, `SECRET_KEY`, `JWT_SECRET_KEY`, `DATA_BACKEND`, `AWS_REGION`, `DYNAMODB_TABLE_PREFIX`, `DYNAMODB_ENDPOINT_URL`, `NOTIFICATION_BACKEND`, `SNS_ORDER_TOPIC_ARN`, `SNS_TOPIC_NAME`, `CORS_ORIGINS`, `SEED_DEMO_DATA`, `DEMO_USER_PASSWORD`
- **Frontend:** `Flask Backend & React UI Source Code/frontend/.env.local` (copy from `frontend/.env.example`)
  - Keys: `VITE_API_PROXY_TARGET`, `VITE_API_BASE_URL`
- Never commit `.env` or `.env.local` files or real secrets.

## Demo Accounts (`SEED_DEMO_DATA=true`, non-production only)

Default local dev password (`DEMO_USER_PASSWORD` in `backend/.env`): `DemoPass@2026`

- **Customer:** `customer@demo.local`
- **Primary Restaurant Owner (Punjab Dhaba — North Indian):** `restaurant@demo.local`
- **Additional Indian Kitchen Owners:** `delhi@demo.local`, `bangalore@demo.local`, `udupi@demo.local`, `hyderabad@demo.local`, `chennai@demo.local`, `kerala@demo.local`, `kolkata@demo.local`, `mumbai@demo.local`, `gujarat@demo.local`
- **International Kitchen Owners:** `seoul@demo.local`, `tokyo@demo.local`, `beijing@demo.local`, `forno@demo.local`, `mexican@demo.local`
- **Delivery Partner:** `delivery@demo.local`

## Preview Mode (AI Studio Sandbox)

AI Studio runs a Node.js 22 container without `pip`/`ensurepip`, so the root `server.ts` provides a matching REST API backed by `node:sqlite` (`Flask Backend & React UI Source Code/backend/instance/preview_nextgen_food.db`) mirroring the Flask routes, schema, RBAC, password hashing (`scrypt`), JWT revocation, and order lifecycle.