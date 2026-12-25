# REST API Documentation

Base URL (Flask local): `http://127.0.0.1:5000/api`  
Base URL (AI Studio preview): `/api`  
Authentication: `Authorization: Bearer <JWT_TOKEN>` (held in memory on client; revocable via `/api/auth/logout`).

## Health
- `GET /api/health` — Returns service status, active `dataBackend` (`sqlite` / `mock` / `dynamodb`), `notificationBackend` (`mock` / `sns`), and `awsLive` boolean.

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register `CUSTOMER`, `RESTAURANT` (auto-creates restaurant profile), or `DELIVERY_PARTNER`.
- `POST /api/auth/login` — Authenticate and receive JWT + user profile.
- `POST /api/auth/logout` *(auth)* — Revoke current JWT `jti` token.
- `GET /api/auth/me` *(auth)* — Return authenticated user.
- `PUT /api/auth/me` *(auth)* — Update `fullName`, `phone`, `address`.

## Customer Catalogue (`/api/customer`)
- `GET /api/customer/restaurants` — Query params: `search`, `category`, `region`, `cuisineOrigin`, `diet`, `maxPrice`, `sort`.
- `GET /api/customer/restaurants/:id` — Restaurant details with full menu and computed `Asia/Kolkata` availability.
- `GET /api/customer/menu-items` — Filter dishes across all kitchens (`trending=true` supported).
- `GET /api/customer/catalog-stats` — Indian/International mix and region distribution.
- `GET /api/customer/catalog-validation` — Image integrity, uniqueness, SHA-256 hash, and mismatch report.
- `GET /api/customer/orders` *(CUSTOMER)* — Authenticated customer's order history.

## Orders & Cancellation (`/api/orders`)
- `POST /api/orders` *(CUSTOMER)* — Validate dish availability in `Asia/Kolkata`, compute subtotal/GST (5%)/delivery fee (free ≥ ₹399 else ₹39) server-side, create order, emit `PLACED` notifications.
- `POST /api/orders/validate-cart` — Check live availability of cart items before checkout.
- `GET /api/orders/:id` *(authorized owner / restaurant / assigned or open-pickup partner)* — Retrieve order details.
- `POST /api/orders/:id/cancel` *(CUSTOMER owner, `PLACED` or `ACCEPTED` with no delivery assigned)* — Cancel order and emit `CANCELLED` notifications.
- `GET /api/orders/:id/notifications` *(same auth as `GET /api/orders/:id`)* — Order notification audit trail with `simulated` flag.

## Notifications (`/api/notifications`)
- `GET /api/notifications` *(auth)* — Role- and owner-scoped feed (`CUSTOMER` own, `RESTAURANT` owned kitchen, `DELIVERY_PARTNER` assigned or open-pickup broadcasts).

## Restaurant Management (`/api/restaurant`)
- `GET /api/restaurant/dashboard` *(RESTAURANT)* — Profile, stats (excluding `REJECTED` & `CANCELLED` from revenue), orders.
- `PUT /api/restaurant/profile` *(RESTAURANT)* — Update kitchen details, `openTime`/`closeTime` (`HH:MM`), `operatingDays`, `isOpen`.
- `GET /api/restaurant/menu` *(RESTAURANT)* — Owned menu items.
- `POST /api/restaurant/menu` *(RESTAURANT)* — Add dish.
- `PUT /api/restaurant/menu/:itemId` *(RESTAURANT owner)* — Update dish and availability schedule.
- `DELETE /api/restaurant/menu/:itemId` *(RESTAURANT owner)* — Delete dish.
- `GET /api/restaurant/orders` *(RESTAURANT)* — Orders for owned kitchen.
- `PATCH /api/restaurant/orders/:orderId/status` *(RESTAURANT owner)* — Enforced transitions: `PLACED → ACCEPTED | REJECTED`, `ACCEPTED → PREPARING | READY_FOR_PICKUP`, `PREPARING → READY_FOR_PICKUP`. Emits notifications.

## Delivery Partner (`/api/delivery`)
- `GET /api/delivery/dashboard` *(DELIVERY_PARTNER)* — Stats (₹45/completed delivery), available orders, assignments.
- `GET /api/delivery/available` *(DELIVERY_PARTNER)* — Unclaimed `READY_FOR_PICKUP` orders.
- `POST /api/delivery/orders/:orderId/accept` *(DELIVERY_PARTNER)* — Claim order (duplicate claim returns `409`). Emits `ASSIGNED` notifications.
- `PATCH /api/delivery/assignments/:deliveryId/pickup` *(assigned partner)* — Mark `PICKED_UP`. Emits notifications.
- `PATCH /api/delivery/assignments/:deliveryId/deliver` *(assigned partner)* — Mark `DELIVERED`. Emits notifications.
