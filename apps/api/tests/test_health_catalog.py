"""Pruebas de salud, cabeceras, catalogo publico y configuracion."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_and_security_headers(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"] == "PetFood API"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "content-security-policy" not in response.headers  # solo aplica a web/docs


def test_seed_catalog_categories_and_counts(client: TestClient) -> None:
    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    categories = response.json()
    assert [category["slug"] for category in categories] == [
        "perros",
        "gatos",
        "peces",
        "aves",
        "roedores",
    ]
    counts = {category["slug"]: category["product_count"] for category in categories}
    assert counts == {"perros": 3, "gatos": 4, "peces": 1, "aves": 1, "roedores": 1}
    assert categories[0]["icon"] == "🐶"


def test_products_pagination_and_sorting(client: TestClient) -> None:
    page = client.get("/api/v1/products", params={"page": 1, "page_size": 4}).json()
    assert page["total"] == 10
    assert page["pages"] == 3
    assert len(page["items"]) == 4
    last_page = client.get("/api/v1/products", params={"page": 3, "page_size": 4}).json()
    assert len(last_page["items"]) == 2

    cheapest = client.get("/api/v1/products", params={"sort": "price_asc", "page_size": 50}).json()
    prices = [item["price_cents"] for item in cheapest["items"]]
    assert prices == sorted(prices)
    assert prices[0] == 4900

    named = client.get("/api/v1/products", params={"sort": "name", "page_size": 50}).json()
    names = [item["name"] for item in named["items"]]
    assert names == sorted(names)


def test_products_filters_and_search(client: TestClient) -> None:
    cats = client.get("/api/v1/products", params={"category": "gatos", "page_size": 50}).json()
    assert cats["total"] == 4
    assert all(item["category"]["slug"] == "gatos" for item in cats["items"])

    offers = client.get("/api/v1/products", params={"on_sale": True, "page_size": 50}).json()
    assert offers["total"] == 5
    assert all(item["is_on_sale"] and item["discount_percent"] > 0 for item in offers["items"])

    featured = client.get("/api/v1/products", params={"featured": True, "page_size": 50}).json()
    assert featured["total"] == 5
    assert all(item["is_featured"] for item in featured["items"])

    search = client.get("/api/v1/products", params={"q": "salmon"}).json()
    assert search["total"] == 1
    assert search["items"][0]["slug"] == "gato-adulto-salmon-3kg"

    empty = client.get("/api/v1/products", params={"category": "no-existe"}).json()
    assert empty["total"] == 0
    assert empty["pages"] == 0


def test_product_detail_by_slug_and_id_and_media(client: TestClient) -> None:
    by_slug = client.get("/api/v1/products/gato-adulto-salmon-3kg")
    assert by_slug.status_code == 200
    product = by_slug.json()
    assert product["price_cents"] == 76900
    assert product["compare_at_price_cents"] == 89900
    assert product["discount_percent"] == 14
    assert product["units_sold"] == 0
    by_id = client.get(f"/api/v1/products/{product['id']}")
    assert by_id.status_code == 200
    assert by_id.json()["id"] == product["id"]
    assert client.get("/api/v1/products/no-existe").status_code == 404

    media = client.get("/media/seed/products/adulto-premium-res-4kg.jpg")
    assert media.status_code == 200
    assert media.content == b"\xff\xd8\xff\xd9"


def test_public_settings_and_validation_errors(client: TestClient) -> None:
    settings = client.get("/api/v1/settings/public")
    assert settings.status_code == 200
    body = settings.json()
    assert body["store_name"] == "PetFood"
    assert body["currency"] == "COP"
    assert body["currency_decimals"] == 0
    assert body["delivery_fee_cents"] == 5000

    invalid = client.get("/api/v1/products", params={"page": 0})
    assert invalid.status_code == 422
    error = invalid.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == "page"


def test_unknown_api_route_uses_error_envelope(client: TestClient) -> None:
    response = client.get("/api/v1/no-existe")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_api_root_without_web_build(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["docs"] == "/api/docs"
    assert response.json()["web"] == "no compilada"
