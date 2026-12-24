"""Catalogue image uniqueness, cuisine ratio, and description integrity tests."""

from app.models import MenuItem, Restaurant
from app.services.catalog_validator import validate_catalog
from app.services.seed_service import seed_demo_data


def test_seeded_catalog_has_unique_images_and_descriptions(app):
    with app.app_context():
        seed_demo_data()
        items = [item.to_dict() for item in MenuItem.query.order_by(MenuItem.id.asc()).all()]
        restaurants = [r.to_dict(include_menu=False) for r in Restaurant.query.order_by(Restaurant.id.asc()).all()]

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
