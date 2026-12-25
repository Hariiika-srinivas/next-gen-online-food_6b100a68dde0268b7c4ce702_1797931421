"""Catalogue image uniqueness, cuisine ratio, and description integrity tests."""

from app.repositories import RestaurantRepository
from app.services.catalog_validator import validate_catalog
from app.services.seed_service import seed_demo_data


def test_seeded_catalog_has_unique_images_and_descriptions(app):
    with app.app_context():
        seed_demo_data()
        repo = RestaurantRepository()
        items = [item.to_dict() for item in repo.list_all_menu_items()]
        restaurants = [r.to_dict(include_menu=False) for r in repo.list_raw_restaurants()]

    report = validate_catalog(items, restaurants)

    assert report["totalDishes"] >= 60
    assert 70.0 <= report["indianPercentage"] <= 80.0
    assert 20.0 <= report["internationalPercentage"] <= 30.0
    assert report["uniqueImageReferences"] == report["totalDishes"]
    assert report["uniqueDescriptions"] == report["totalDishes"]
    assert report["duplicateImageReferences"] == []
    assert report["duplicateImageHashes"] == []
    assert report["missingImages"] == []
    assert report["placeholderImages"] == []
    assert report["suspectedMismatches"] == []
    assert report["repeatedDescriptions"] == []
    assert report["duplicateNames"] == []
    assert report["isClean"] is True


def test_catalog_validator_detects_duplicates_and_mismatches():
    sample = [
        {
            "id": 1,
            "name": "Masala Dosa",
            "cuisine": "South Indian",
            "region": "South Indian",
            "cuisineOrigin": "INDIAN",
            "description": "Crispy rice crepe",
            "imageUrl": "dish_masala_dosa",
        },
        {
            "id": 2,
            "name": "Street Tacos",
            "cuisine": "Mexican",
            "region": "Mexican",
            "cuisineOrigin": "INTERNATIONAL",
            "description": "Crispy rice crepe",
            "imageUrl": "dish_mezze_platter",
        },
        {
            "id": 3,
            "name": "Plain Idli",
            "cuisine": "South Indian",
            "region": "South Indian",
            "cuisineOrigin": "INDIAN",
            "description": "Steamed rice cake",
            "imageUrl": "",
        },
    ]

    report = validate_catalog(sample)
    assert report["isClean"] is False
    assert len(report["missingImages"]) == 1
    assert len(report["repeatedDescriptions"]) == 1
    assert len(report["suspectedMismatches"]) == 1


def test_catalog_validation_endpoint(client):
    res = client.get("/api/customer/catalog-validation")
    assert res.status_code == 200
    data = res.get_json()
    assert data["isClean"] is True
    assert data["missingImages"] == []
    assert data["duplicateImageReferences"] == []


def test_customer_catalog_endpoints_and_filters(app, client):
    with app.app_context():
        seed_demo_data()

    # Full restaurants list
    rest_res = client.get("/api/customer/restaurants")
    assert rest_res.status_code == 200
    restaurants = rest_res.get_json()["restaurants"]
    assert len(restaurants) == 15
    assert all("id" in r and "name" in r and "cuisineOrigin" in r and "region" in r for r in restaurants)

    # Full menu items list
    menu_res = client.get("/api/customer/menu-items")
    assert menu_res.status_code == 200
    items = menu_res.get_json()["items"]
    assert len(items) == 80
    assert all("id" in i and "restaurantId" in i and "price" in i and "isAvailable" in i for i in items)

    # Origin + region + 'All Regions' handling
    all_reg_res = client.get("/api/customer/restaurants?region=All%20Regions")
    assert all_reg_res.status_code == 200
    assert len(all_reg_res.get_json()["restaurants"]) == 15

    indian_res = client.get("/api/customer/restaurants?cuisineOrigin=INDIAN")
    assert indian_res.status_code == 200
    assert len(indian_res.get_json()["restaurants"]) == 10

    street_res = client.get("/api/customer/menu-items?category=Street%20Food")
    assert street_res.status_code == 200
    assert len(street_res.get_json()["items"]) > 0

    # Price sorting
    asc_res = client.get("/api/customer/menu-items?sort=price_asc")
    assert asc_res.status_code == 200
    asc_prices = [i["price"] for i in asc_res.get_json()["items"]]
    assert asc_prices == sorted(asc_prices)

    # Restaurant detail with menu items attached
    detail_res = client.get(f"/api/customer/restaurants/{restaurants[0]['id']}")
    assert detail_res.status_code == 200
    detail = detail_res.get_json()["restaurant"]
    assert detail["id"] == restaurants[0]["id"]
    assert isinstance(detail["menuItems"], list)
    assert len(detail["menuItems"]) > 0
