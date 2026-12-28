"""Pruebas de direcciones y favoritos del cliente autenticado."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.helpers import bearer, create_address, find_product, register_customer


def _customer(client: TestClient, email: str = "direcciones@example.com") -> dict[str, str]:
    return bearer(register_customer(client, email=email))


def test_address_lifecycle_and_single_default(client: TestClient) -> None:
    headers = _customer(client)
    assert client.get("/api/v1/addresses", headers=headers).json() == []

    first = create_address(client, headers, label="Casa")
    assert first["is_default"] is True  # la primera direccion siempre es predeterminada
    second = create_address(
        client, headers, label="Trabajo", line1="Calle 100 # 20-30", is_default=False
    )
    assert second["is_default"] is False

    listed = client.get("/api/v1/addresses", headers=headers).json()
    assert [item["label"] for item in listed] == ["Casa", "Trabajo"]

    # Marcar como predeterminada quita el flag a la anterior.
    promoted = client.patch(
        f"/api/v1/addresses/{second['id']}",
        json={"is_default": True, "notes": "Porton negro"},
        headers=headers,
    )
    assert promoted.status_code == 200
    assert promoted.json()["is_default"] is True
    assert promoted.json()["notes"] == "Porton negro"
    current = client.get("/api/v1/addresses", headers=headers).json()
    defaults = [item["label"] for item in current if item["is_default"]]
    assert defaults == ["Trabajo"]

    # Campos no nulos no admiten null.
    bad = client.patch(f"/api/v1/addresses/{second['id']}", json={"line1": None}, headers=headers)
    assert bad.status_code == 400
    invalid = client.patch(
        f"/api/v1/addresses/{second['id']}", json={"phone": "abc"}, headers=headers
    )
    assert invalid.status_code == 422

    # Al eliminar la predeterminada, otra direccion hereda el flag.
    assert client.delete(f"/api/v1/addresses/{second['id']}", headers=headers).status_code == 204
    remaining = client.get("/api/v1/addresses", headers=headers).json()
    assert len(remaining) == 1 and remaining[0]["is_default"] is True
    assert client.delete(f"/api/v1/addresses/{second['id']}", headers=headers).status_code == 404


def test_addresses_are_scoped_to_owner(client: TestClient) -> None:
    owner_headers = _customer(client, "duena@example.com")
    other_headers = _customer(client, "intruso@example.com")
    address = create_address(client, owner_headers)

    assert client.get("/api/v1/addresses", headers=other_headers).json() == []
    assert (
        client.patch(
            f"/api/v1/addresses/{address['id']}", json={"label": "Robada"}, headers=other_headers
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/api/v1/addresses/{address['id']}", headers=other_headers).status_code
        == 404
    )
    assert client.get("/api/v1/addresses", headers={"Authorization": "Bearer x"}).status_code == 401


def test_favorites_toggle_and_visibility(client: TestClient) -> None:
    headers = _customer(client, "favoritos@example.com")
    assert client.get("/api/v1/favorites", headers=headers).json() == []

    product = find_product(client, "gato-adulto-salmon-3kg")
    assert client.post(f"/api/v1/favorites/{product['id']}", headers=headers).status_code == 204
    # Agregar dos veces es idempotente.
    assert client.post(f"/api/v1/favorites/{product['id']}", headers=headers).status_code == 204
    favorites = client.get("/api/v1/favorites", headers=headers).json()
    assert [item["id"] for item in favorites] == [product["id"]]
    assert favorites[0]["units_sold"] == 0

    assert client.post("/api/v1/favorites/99999", headers=headers).status_code == 404
    assert client.delete(f"/api/v1/favorites/{product['id']}", headers=headers).status_code == 204
    assert client.delete(f"/api/v1/favorites/{product['id']}", headers=headers).status_code == 204
    assert client.get("/api/v1/favorites", headers=headers).json() == []
    assert client.get("/api/v1/favorites").status_code == 401
