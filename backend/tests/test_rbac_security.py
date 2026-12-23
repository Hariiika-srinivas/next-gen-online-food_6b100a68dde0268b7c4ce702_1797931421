from tests.conftest import auth_headers, register_user


def test_role_and_ownership_isolation(client):
    rest_a = register_user(
        client, "Owner A", "ownera@rest.local", "RestPass123!", "RESTAURANT", restaurantName="Rest A"
    )
    rest_b = register_user(
        client, "Owner B", "ownerb@rest.local", "RestPass123!", "RESTAURANT", restaurantName="Rest B"
    )
    cust_a = register_user(client, "Cust A", "custa@cust.local", "CustPass123!", "CUSTOMER")
    cust_b = register_user(client, "Cust B", "custb@cust.local", "CustPass123!", "CUSTOMER")
    partner = register_user(client, "Partner", "partner@del.local", "DelPass123!", "DELIVERY_PARTNER")

    # Customer cannot hit restaurant or delivery endpoints
    assert client.get("/api/restaurant/dashboard", headers=auth_headers(cust_a["token"])).status_code == 403
    assert client.get("/api/delivery/dashboard", headers=auth_headers(cust_a["token"])).status_code == 403
    assert client.get("/api/customer/orders", headers=auth_headers(partner["token"])).status_code == 403

    # Restaurant A creates item; Restaurant B cannot edit or delete it
    item_res = client.post(
        "/api/restaurant/menu",
        json={"name": "Secret Dish", "category": "Curry", "price": 11.0},
        headers=auth_headers(rest_a["token"]),
    )
    item_id = item_res.get_json()["item"]["id"]

    assert (
        client.put(
            f"/api/restaurant/menu/{item_id}",
            json={"price": 99.0},
            headers=auth_headers(rest_b["token"]),
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/restaurant/menu/{item_id}", headers=auth_headers(rest_b["token"])
        ).status_code
        == 403
    )

    # Customer A places order; Customer B cannot read it
    rest_a_id = client.get("/api/restaurant/dashboard", headers=auth_headers(rest_a["token"])).get_json()["restaurant"]["id"]
    order_res = client.post(
        "/api/orders",
        json={
            "restaurantId": rest_a_id,
            "items": [{"menuItemId": item_id, "quantity": 1}],
            "deliveryAddress": "123 Private Rd",
            "contactPhone": "9999988888",
        },
        headers=auth_headers(cust_a["token"]),
    )
    order_id = order_res.get_json()["order"]["id"]

    assert client.get(f"/api/orders/{order_id}", headers=auth_headers(cust_b["token"])).status_code == 403
