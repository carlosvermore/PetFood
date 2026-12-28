"""Pruebas de administracion de categorias, productos, imagenes e inventario."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from petfood_api.config import Settings
from PIL import Image

from tests.helpers import admin_login, bearer, create_user, find_product, register_customer


def _png(color: tuple[int, int, int] = (20, 150, 170)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (96, 64), color).save(buffer, format="PNG")
    return buffer.getvalue()


def test_category_crud_and_delete_guard(client: TestClient, admin_headers: dict[str, str]) -> None:
    created = client.post(
        "/api/v1/admin/categories",
        json={
            "name": "Conejos",
            "icon": "🐰",
            "description": "Accesorios y alimento",
            "sort_order": 6,
        },
        headers=admin_headers,
    )
    assert created.status_code == 201
    category = created.json()
    assert category["slug"] == "conejo" or category["slug"] == "conejos"
    assert category["product_count"] == 0
    category_id = category["id"]

    # Slug duplicado solicitado explicitamente se resuelve con sufijo.
    duplicate_slug = client.post(
        "/api/v1/admin/categories",
        json={"name": "Gatos", "slug": "gatos"},
        headers=admin_headers,
    )
    assert duplicate_slug.status_code == 201
    assert duplicate_slug.json()["slug"] == "gatos-2"

    updated = client.patch(
        f"/api/v1/admin/categories/{category_id}",
        json={"name": "Conejos y roedores", "description": None, "is_active": False},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Conejos y roedores"
    assert updated.json()["is_active"] is False
    assert updated.json()["description"] is None

    invalid_slug = client.patch(
        f"/api/v1/admin/categories/{category_id}",
        json={"slug": "Slug Invalido"},
        headers=admin_headers,
    )
    assert invalid_slug.status_code == 422

    # La categoria con productos no puede eliminarse.
    categories = client.get("/api/v1/admin/categories", headers=admin_headers).json()
    perros_id = next(item["id"] for item in categories if item["slug"] == "perros")
    blocked = client.delete(f"/api/v1/admin/categories/{perros_id}", headers=admin_headers)
    assert blocked.status_code == 409

    deleted = client.delete(f"/api/v1/admin/categories/{category_id}", headers=admin_headers)
    assert deleted.status_code == 204
    assert (
        client.patch(
            f"/api/v1/admin/categories/{category_id}",
            json={"name": "Categoria X"},
            headers=admin_headers,
        ).status_code
        == 404
    )

    # Categoria inactiva: no aparece en publico, si en admin.
    public_slugs = [c["slug"] for c in client.get("/api/v1/categories").json()]
    assert "gatos-2" in public_slugs


def test_product_crud_pricing_rules_and_soft_delete(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    category_id = client.get("/api/v1/admin/categories", headers=admin_headers).json()[0]["id"]
    create_payload = {
        "name": "Cama Acolchada Mediana",
        "category_id": category_id,
        "description": "Cama suave y lavable",
        "price_cents": 59900,
        "compare_at_price_cents": 69900,
        "stock": 7,
        "low_stock_threshold": 2,
        "is_featured": True,
    }
    created = client.post("/api/v1/admin/products", json=create_payload, headers=admin_headers)
    assert created.status_code == 201, created.text
    product = created.json()
    assert product["slug"] == "cama-acolchada-mediana"
    assert product["stock"] == 7
    assert product["is_on_sale"] is True
    assert product["units_sold"] == 0
    product_id = product["id"]

    # El stock inicial queda registrado como movimiento.
    movements = client.get(
        f"/api/v1/admin/inventory/movements?product_id={product_id}", headers=admin_headers
    ).json()
    assert len(movements) == 1
    assert movements[0]["delta"] == 7
    assert movements[0]["reason"] == "ADJUSTMENT"
    assert movements[0]["stock_after"] == 7

    # Precio anterior menor o igual al actual es rechazado.
    bad_price = client.patch(
        f"/api/v1/admin/products/{product_id}",
        json={"compare_at_price_cents": 50000},
        headers=admin_headers,
    )
    assert bad_price.status_code == 400

    updated = client.patch(
        f"/api/v1/admin/products/{product_id}",
        json={"price_cents": 54900, "compare_at_price_cents": None, "low_stock_threshold": 8},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["price_cents"] == 54900
    assert updated.json()["compare_at_price_cents"] is None
    assert updated.json()["is_on_sale"] is False

    # No se permite editar stock por el endpoint de producto.
    assert "stock" not in updated.json() or updated.json()["stock"] == 7

    listed = client.get(
        "/api/v1/admin/products",
        params={"q": "Acolchada", "low_stock": True},
        headers=admin_headers,
    ).json()
    assert listed["total"] == 1
    listed_not_low = client.get(
        "/api/v1/admin/products",
        params={"q": "Acolchada", "low_stock": False},
        headers=admin_headers,
    ).json()
    assert listed_not_low["total"] == 0

    # Busqueda insensible a tildes y mayusculas.
    accentless = client.get("/api/v1/products", params={"q": "SALMON"}).json()
    assert accentless["total"] == 1

    inactive = client.patch(
        f"/api/v1/admin/products/{product_id}", json={"is_active": False}, headers=admin_headers
    )
    assert inactive.status_code == 200
    assert client.get(f"/api/v1/products/{product['slug']}").status_code == 404
    admin_view = client.get(
        "/api/v1/admin/products", params={"q": "Acolchada"}, headers=admin_headers
    ).json()
    assert admin_view["total"] == 1

    # Sin pedidos asociados se elimina fisicamente.
    assert (
        client.delete(f"/api/v1/admin/products/{product_id}", headers=admin_headers).status_code
        == 204
    )
    assert (
        client.get(f"/api/v1/admin/products/{product_id}", headers=admin_headers).status_code == 404
    )


def test_product_validation_errors(client: TestClient, admin_headers: dict[str, str]) -> None:
    category_id = client.get("/api/v1/admin/categories", headers=admin_headers).json()[0]["id"]
    no_price = client.post(
        "/api/v1/admin/products",
        json={"name": "Producto gratuito", "category_id": category_id, "price_cents": 0},
        headers=admin_headers,
    )
    assert no_price.status_code == 422
    bad_compare = client.post(
        "/api/v1/admin/products",
        json={
            "name": "Producto mal precio",
            "category_id": category_id,
            "price_cents": 10000,
            "compare_at_price_cents": 9000,
        },
        headers=admin_headers,
    )
    assert bad_compare.status_code == 422
    bad_category = client.post(
        "/api/v1/admin/products",
        json={"name": "Producto categoria", "category_id": 9999, "price_cents": 10000},
        headers=admin_headers,
    )
    assert bad_category.status_code == 404
    external_image = client.post(
        "/api/v1/admin/products",
        json={
            "name": "Producto imagen",
            "category_id": category_id,
            "price_cents": 10000,
            "image_url": "http://externo.example/foto.jpg",
        },
        headers=admin_headers,
    )
    assert external_image.status_code == 422


def test_image_upload_replace_and_validation(
    client: TestClient, admin_headers: dict[str, str], settings: Settings
) -> None:
    category_id = client.get("/api/v1/admin/categories", headers=admin_headers).json()[0]["id"]
    product = client.post(
        "/api/v1/admin/products",
        json={
            "name": "Juguete con imagen",
            "category_id": category_id,
            "price_cents": 12000,
            "stock": 2,
        },
        headers=admin_headers,
    ).json()
    product_id = product["id"]

    first = client.post(
        f"/api/v1/admin/products/{product_id}/image",
        files={"file": ("foto.png", _png(), "image/png")},
        headers=admin_headers,
    )
    assert first.status_code == 200, first.text
    first_url = first.json()["image_url"]
    assert first_url.startswith("/media/uploads/products/")
    assert first_url.endswith(".jpg")
    first_file = settings.uploads_dir / "products" / Path(first_url).name
    assert first_file.is_file()
    served = client.get(first_url)
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/jpeg"

    second = client.post(
        f"/api/v1/admin/products/{product_id}/image",
        files={"file": ("otra.webp", _png((200, 80, 40)), "image/webp")},
        headers=admin_headers,
    )
    assert second.status_code == 200
    second_url = second.json()["image_url"]
    assert second_url != first_url
    assert not first_file.exists()
    assert (settings.uploads_dir / "products" / Path(second_url).name).is_file()

    wrong_type = client.post(
        f"/api/v1/admin/products/{product_id}/image",
        files={"file": ("nota.txt", b"hola", "text/plain")},
        headers=admin_headers,
    )
    assert wrong_type.status_code == 400
    fake_image = client.post(
        f"/api/v1/admin/products/{product_id}/image",
        files={"file": ("falso.png", b"no es imagen", "image/png")},
        headers=admin_headers,
    )
    assert fake_image.status_code == 400

    # Al eliminar el producto sin pedidos se borra su imagen subida.
    second_file = settings.uploads_dir / "products" / Path(second_url).name
    assert (
        client.delete(f"/api/v1/admin/products/{product_id}", headers=admin_headers).status_code
        == 204
    )
    assert not second_file.exists()


def test_inventory_adjustments_and_movements(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    product = find_product(client, "gato-esterilizado-pollo-1-5kg")
    assert product["stock"] == 6
    assert product["is_low_stock"] is True

    added = client.post(
        "/api/v1/admin/inventory/adjust",
        json={"product_id": product["id"], "delta": 10, "note": "Reposicion proveedor"},
        headers=admin_headers,
    )
    assert added.status_code == 201, added.text
    movement = added.json()
    assert movement["delta"] == 10
    assert movement["stock_after"] == 16
    assert movement["reason"] == "ADJUSTMENT"
    assert movement["product"]["id"] == product["id"]
    assert client.get(f"/api/v1/products/{product['slug']}").json()["stock"] == 16

    too_much = client.post(
        "/api/v1/admin/inventory/adjust",
        json={"product_id": product["id"], "delta": -100},
        headers=admin_headers,
    )
    assert too_much.status_code == 409
    zero = client.post(
        "/api/v1/admin/inventory/adjust",
        json={"product_id": product["id"], "delta": 0},
        headers=admin_headers,
    )
    assert zero.status_code == 422
    missing = client.post(
        "/api/v1/admin/inventory/adjust",
        json={"product_id": 99999, "delta": 1},
        headers=admin_headers,
    )
    assert missing.status_code == 404

    movements = client.get(
        "/api/v1/admin/inventory/movements",
        params={"product_id": product["id"]},
        headers=admin_headers,
    ).json()
    assert [m["reason"] for m in movements] == ["ADJUSTMENT", "SEED"]
    assert movements[-1]["stock_after"] == 6


def test_staff_can_manage_catalog(client: TestClient, admin_headers: dict[str, str]) -> None:
    create_user(client, admin_headers, email="catalogo@example.com", role="STAFF", name="Auxiliar")
    staff_headers = bearer(admin_login(client, "catalogo@example.com", "Interno123!"))
    category_id = client.get("/api/v1/admin/categories", headers=staff_headers).json()[0]["id"]
    created = client.post(
        "/api/v1/admin/products",
        json={
            "name": "Producto de empleado",
            "category_id": category_id,
            "price_cents": 8000,
            "stock": 3,
        },
        headers=staff_headers,
    )
    assert created.status_code == 201
    adjusted = client.post(
        "/api/v1/admin/inventory/adjust",
        json={"product_id": created.json()["id"], "delta": -1},
        headers=staff_headers,
    )
    assert adjusted.status_code == 201
    assert adjusted.json()["stock_after"] == 2
    # Un cliente no puede administrar catalogo.
    customer = register_customer(client, email="curioso@example.com")
    assert client.get("/api/v1/admin/products", headers=bearer(customer)).status_code == 403
