# Milestone 1 — Task 1.1 Evidence Guide
## Core Flask Application Setup

**Project:** Next-Gen Online Food Delivery Platform Powered by Flask and AWS EC2, DynamoDB, IAM, and SNS  
**Project Leader:** M Harika  
**Team Size:** 5 members  
**Scope:** Task 1.1 (Backend foundation only — no AWS resources provisioned)

---

### Screenshots to Capture Manually

Do not fabricate screenshots. Run the backend locally with Python 3.12 and capture genuine screenshots saved in this folder (`evidence/milestone-1/task-1.1/`):

1. `01_backend_structure.png` — Expanded `backend/` folder tree in VS Code showing `app/`, `models/`, `repositories/`, `services/`, `routes/`, `utils/`, `tests/`, `run.py`, `requirements.txt`.
2. `02_app_factory.png` — `backend/app/__init__.py` showing `create_app()`, blueprint registrations, CORS setup, and error handlers.
3. `03_config.png` — `backend/app/config.py` showing `DevelopmentConfig`, `TestingConfig`, and `ProductionConfig`.
4. `04_blueprints.png` — `backend/app/routes/__init__.py` and one route file (e.g., `backend/app/routes/orders.py`).
5. `05_models.png` — `backend/app/models/order.py` and `backend/app/models/user.py` showing relationships and PBKDF2 hashing.
6. `06_sqlite_setup.png` — SQLite file `backend/instance/nextgen_food.db` created after startup (or DB browser showing the 7 tables: `users`, `restaurants`, `menu_items`, `orders`, `order_items`, `deliveries`, `revoked_tokens`).
7. `07_flask_running.png` — Terminal showing `python run.py` listening on `http://127.0.0.1:5000`.
8. `08_health_response.png` — Browser or Postman/curl response for `GET http://127.0.0.1:5000/api/health` returning `200 OK` JSON.
9. `09_pytest_results.png` — Terminal output of `pytest -v` executed from `backend/`.

---

### Local Setup & Verification Commands

```bash
cd backend
python3 -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

Run tests in a second terminal:

```bash
cd backend
source .venv/bin/activate
pytest -v
```

---

### SkillWallet Description (Task 1.1)

Implemented the modular Python Flask backend using the application factory pattern (`create_app()`) with separate Development, Testing, and Production configurations. Configured SQLAlchemy ORM over local SQLite with seven relational models (`User`, `Restaurant`, `MenuItem`, `Order`, `OrderItem`, `Delivery`, `RevokedToken`), repository/service layers structured for future DynamoDB migration (Milestone 2), PBKDF2 password hashing, JWT authentication with logout revocation, role-based access control across `CUSTOMER`, `RESTAURANT`, and `DELIVERY_PARTNER` roles, resource-ownership checks, five REST Blueprints (`/api/auth`, `/api/customer`, `/api/restaurant`, `/api/delivery`, `/api/orders`), `/api/health`, idempotent opt-in demo seeding (`SEED_DEMO_DATA=true`), and automated `pytest` suites.
