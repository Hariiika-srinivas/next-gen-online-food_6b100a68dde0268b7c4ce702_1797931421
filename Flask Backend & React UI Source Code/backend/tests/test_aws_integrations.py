"""Tests for Milestone 2/3 integrations in Flask (DynamoDB bridge, SNS mock, cancel RBAC)."""

from tests.conftest import auth_headers, register_user


def test_health_reports_backend_modes(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "ok"
    assert body["dataBackend"] in {"sqlite", "mock", "dynamodb"}
    assert body["notificationBackend"] in {"mock", "sns"}
    assert body["awsLive"] is False


def test_order_lifecycle_emits_role_scoped_notifications(client):
    rest_auth = register_user(
        client,
        "Chef Demo",
        "chef_notif@example.com",
        "StrongPass123!",
        "RESTAURANT",
        restaurantName="Test Spice Kitchen",
        cuisine="North Indian",
    )
    cust_auth = register_user(
        client, "Cust Demo", "cust_notif@example.com", "StrongPass123!", "CUSTOMER"
    )
    other_cust = register_user(
        client, "Other Cust", "other_notif@example.com", "StrongPass123!", "CUSTOMER"
    )
    partner_auth = register_user(
        client, "Rider Demo", "rider_notif@example.com", "StrongPass123!", "DELIVERY_PARTNER"
    )

    menu_res = client.post(
        "/api/restaurant/menu",
        headers=auth_headers(rest_auth["token"]),
        json={"name": "Paneer Butter Masala", "category": "Curries", "price": 280, "isVeg": True},
    )
    assert menu_res.status_code == 201
    item_id = menu_res.get_json()["item"]["id"]

    rest_id = client.get("/api/restaurant/dashboard", headers=auth_headers(rest_auth["token"])).get_json()["restaurant"]["id"]
    order_res = client.post(
        "/api/orders",
        headers=auth_headers(cust_auth["token"]),
        json={
            "restaurantId": rest_id,
            "deliveryAddress": "12 MG Road, Bengaluru",
            "contactPhone": "+91 98765 00001",
            "paymentMethod": "COD",
            "items": [{"menuItemId": item_id, "quantity": 1}],
        },
    )
    assert order_res.status_code == 201
    order_id = order_res.get_json()["order"]["id"]

    # Unrelated customer cannot inspect notifications for another customer's order
    forbidden = client.get(
        f"/api/orders/{order_id}/notifications",
        headers=auth_headers(other_cust["token"]),
    )
    assert forbidden.status_code == 403

    # Move through full lifecycle
    assert client.patch(
        f"/api/restaurant/orders/{order_id}/status",
        headers=auth_headers(rest_auth["token"]),
        json={"status": "ACCEPTED"},
    ).status_code == 200
    assert client.patch(
        f"/api/restaurant/orders/{order_id}/status",
        headers=auth_headers(rest_auth["token"]),
        json={"status": "PREPARING"},
    ).status_code == 200
    assert client.patch(
        f"/api/restaurant/orders/{order_id}/status",
        headers=auth_headers(rest_auth["token"]),
        json={"status": "READY_FOR_PICKUP"},
    ).status_code == 200

    accept_res = client.post(
        f"/api/delivery/orders/{order_id}/accept",
        headers=auth_headers(partner_auth["token"]),
    )
    assert accept_res.status_code == 201
    delivery_id = accept_res.get_json()["delivery"]["id"]

    assert client.patch(
        f"/api/delivery/assignments/{delivery_id}/pickup",
        headers=auth_headers(partner_auth["token"]),
    ).status_code == 200
    assert client.patch(
        f"/api/delivery/assignments/{delivery_id}/deliver",
        headers=auth_headers(partner_auth["token"]),
    ).status_code == 200

    # Customer cannot cancel delivered order
    assert client.post(
        f"/api/orders/{order_id}/cancel",
        headers=auth_headers(cust_auth["token"]),
    ).status_code == 400

    # Verify customer notification trail recorded with simulated=True
    notes_res = client.get(
        f"/api/orders/{order_id}/notifications",
        headers=auth_headers(cust_auth["token"]),
    )
    assert notes_res.status_code == 200
    notes = notes_res.get_json()["notifications"]
    assert len(notes) >= 6
    assert all(n["simulated"] is True for n in notes)


def test_customer_can_cancel_placed_order_only_if_owner(client):
    rest_auth = register_user(
        client,
        "Chef Cancel",
        "chef_cancel@example.com",
        "StrongPass123!",
        "RESTAURANT",
        restaurantName="Cancel Test Kitchen",
    )
    cust_auth = register_user(
        client, "Cust Cancel", "cust_cancel@example.com", "StrongPass123!", "CUSTOMER"
    )
    other_auth = register_user(
        client, "Other Cancel", "other_cancel@example.com", "StrongPass123!", "CUSTOMER"
    )
    item_id = client.post(
        "/api/restaurant/menu",
        headers=auth_headers(rest_auth["token"]),
        json={"name": "Masala Chai", "category": "Beverages", "price": 45, "isVeg": True},
    ).get_json()["item"]["id"]
    rest_id = client.get("/api/restaurant/dashboard", headers=auth_headers(rest_auth["token"])).get_json()["restaurant"]["id"]
    order_id = client.post(
        "/api/orders",
        headers=auth_headers(cust_auth["token"]),
        json={
            "restaurantId": rest_id,
            "deliveryAddress": "14 Jubilee Hills, Hyderabad",
            "contactPhone": "+91 98765 00002",
            "paymentMethod": "COD",
            "items": [{"menuItemId": item_id, "quantity": 2}],
        },
    ).get_json()["order"]["id"]

    # Another customer is blocked
    assert client.post(
        f"/api/orders/{order_id}/cancel",
        headers=auth_headers(other_auth["token"]),
    ).status_code == 403

    # Owner succeeds
    cancel_res = client.post(
        f"/api/orders/{order_id}/cancel",
        headers=auth_headers(cust_auth["token"]),
    )
    assert cancel_res.status_code == 200
    assert cancel_res.get_json()["order"]["status"] == "CANCELLED"

    # Cancelled order must not inflate restaurant revenue
    dash = client.get("/api/restaurant/dashboard", headers=auth_headers(rest_auth["token"])).get_json()
    assert dash["stats"]["totalRevenue"] == 0.0
