# Milestone 1 — Task 1.2 Evidence Guide
## React Frontend UI Development

**Project:** Next-Gen Online Food Delivery Platform Powered by Flask and AWS EC2, DynamoDB, IAM, and SNS  
**Project Leader:** M Harika  
**Team Size:** 5 members  
**Scope:** Task 1.2 (React + Vite + Tailwind frontend connected to REST API)

---

### Screenshots to Capture Manually

Run the application locally and capture genuine browser screenshots saved in this folder (`evidence/milestone-1/task-1.2/`):

1. `01_frontend_structure.png` — Expanded `src/` tree showing `api/`, `components/`, `context/`, `pages/`, `imageAssets.ts`, `types.ts`.
2. `02_vite_tailwind_config.png` — `vite.config.ts` and `package.json` showing React, Vite, Tailwind, React Router, Axios, Lucide React, and Recharts.
3. `03_landing_page.png` — Full landing page (`/`) showing navigation bar, hero section, search, categories, featured restaurants, popular dishes, and sample feedback.
4. `04_login_register.png` — `/login` and `/register` pages showing role selector and validation.
5. `05_customer_dashboard.png` — `/customer` browsing restaurants/menus with category and price filters.
6. `06_working_cart.png` — Slide-over cart drawer with items, quantity steppers, subtotal/delivery/tax/total math, and COD checkout form.
7. `07_restaurant_dashboard.png` — `/restaurant` sidebar dashboard showing KPIs, Recharts order status chart, incoming orders, and menu CRUD table.
8. `08_delivery_dashboard.png` — `/delivery` sidebar dashboard showing available pickups, active assignment, and completed history.
9. `09_order_workflow.png` — `/orders/:id` timeline showing a real order progressing from `PLACED` through `DELIVERED`.
10. `10_responsive_mobile.png` — Chrome DevTools mobile viewport (~390px) demonstrating responsive navigation and grids.

---

### Local Frontend Commands (Connect to Flask Backend)

```bash
npm install
# Create .env.local with:
# VITE_API_PROXY_TARGET=http://127.0.0.1:5000
npm run dev
```

Open `http://localhost:3000`. Every `/api/*` request proxies to Flask running on `http://127.0.0.1:5000`.

---

### SkillWallet Description (Task 1.2)

Built the responsive React, Vite, and Tailwind CSS frontend connected to the REST API through a centralized Axios client with in-memory JWT Bearer authentication, React Router navigation, protected role routes, persistent single-restaurant cart state, toast notifications, and confirmation dialogs. Delivered a customer-facing landing page and ordering workspace with restaurant/dish search, category and price filters, cart checkout, and order tracking, alongside separate sidebar dashboards with Recharts analytics for restaurants (menu CRUD, availability toggles, order acceptance/preparation workflow) and delivery partners (available pickups, trip acceptance, pickup/delivery completion).
