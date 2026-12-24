from tests.conftest import auth_headers, register_user


def test_complete_order_lifecycle(client):
    rest = register_user(
        client,
        "Chef Luca",
        "luca@kitchen.local",
        "ChefPass123!",
        "RESTAURANT",
        restaurantName="Forno Test Kitchen",
        cuisine="Italian",
        address="12 Oven Lane",
    )
    rest_headers = auth_headers(rest["token"])

    menu_res = client.post(
        "/api/restaurant/menu",
        json={
            "name": "Paneer Butter Masala",
            "category": "Curries",
            "cuisine": "North Indian",
            "region": "North Indian",
            "cuisineOrigin": "INDIAN",
            "price": 299.0,
            "isVeg": True,
        },
        headers=rest_headers,
    )
    assert menu_res.status_code == 201
    item_id = menu_res.get_json()["item"]["id"]

    rest_list = client.get("/api/customer/restaurants").get_json()["restaurants"]
    restaurant_id = rest_list[0]["id"]

    cust = register_user(client, "Ananya", "ananya@cust.local", "CustPass123!", "CUSTOMER")
    cust_headers = auth_headers(cust["token"])

    order_res = client.post(
        "/api/orders",
        json={
            "restaurantId": restaurant_id,
            "items": [{"menuItemId": item_id, "quantity": 2}],
            "deliveryAddress": "44 Park Avenue",
            "contactPhone": "+91 90000 11111",
            "paymentMethod": "COD",
        },
        headers=cust_headers,
    )
    assert order_res.status_code == 201
    order = order_res.get_json()["order"]
    assert order["status"] == "PLACED"
    assert order["subtotal"] == 598.0
    assert order["deliveryFee"] == 0.0
    order_id = order["id"]

    # Illegal skip transition rejected
    illegal = client.patch(
        f"/api/restaurant/orders/{order_id}/status",
        json={"status": "READY_FOR_PICKUP"},
        headers=rest_headers,
    )
    assert illegal.status_code == 400

    # Valid restaurant progression
    for status in ("ACCEPTED", "PREPARING", "READY_FOR_PICKUP"):
        upd = client.patch(
            f"/api/restaurant/orders/{order_id}/status",
            json={"status": status},
            headers=rest_headers,
        )
        assert upd.status_code == 200
        assert upd.get_json()["order"]["status"] == status

    # Delivery partner claims, picks up, and delivers
    partner = register_user(client, "Vikram", "vikram@del.local", "DelPass123!", "DELIVERY_PARTNER")
    partner_headers = auth_headers(partner["token"])

    available = client.get("/api/delivery/available", headers=partner_headers)
    assert available.status_code == 200
    assert any(o["id"] == order_id for o in available.get_json()["orders"])

    accept = client.post(f"/api/delivery/orders/{order_id}/accept", headers=partner_headers)
    assert accept.status_code == 201
    delivery_id = accept.get_json()["delivery"]["id"]

    picked = client.patch(f"/api/delivery/assignments/{delivery_id}/pickup", headers=partner_headers)
    assert picked.status_code == 200
    assert picked.get_json()["order"]["status"] == "PICKED_UP"

    delivered = client.patch(f"/api/delivery/assignments/{delivery_id}/deliver", headers=partner_headers)
    assert delivered.status_code == 200
    assert delivered.get_json()["order"]["status"] == "DELIVERED"

    # Customer sees final delivered status
    seen = client.get(f"/api/orders/{order_id}", headers=cust_headers)
    assert seen.status_code == 200
    assert seen.get_json()["order"]["status"] == "DELIVERED"
