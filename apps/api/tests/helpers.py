"""Funciones auxiliares para las pruebas de integracion HTTP."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

DEFAULT_PASSWORD = "Cliente123!"
DEFAULT_ADDRESS = {
    "label": "Casa",
    "recipient_name": "Laura Gomez",
    "phone": "3001234567",
    "line1": "Carrera 45 # 12-34",
    "city": "Bogota",
    "notes": "Apartamento 302",
    "is_default": True,
}


def bearer(tokens: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def register_customer(
    client: TestClient,
    email: str = "cliente@example.com",
    name: str = "Cliente Prueba",
    password: str = DEFAULT_PASSWORD,
    phone: str | None = "3000000000",
) -> dict[str, Any]:
    payload: dict[str, Any] = {"name": name, "email": email, "password": password}
    if phone is not None:
        payload["phone"] = phone
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def admin_login(
    client: TestClient, email: str = "admin@petfood.com", password: str = "Admin1234!"
) -> dict:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()


def create_address(client: TestClient, headers: dict[str, str], **overrides: Any) -> dict[str, Any]:
    payload = {**DEFAULT_ADDRESS, **overrides}
    response = client.post("/api/v1/addresses", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def find_product(client: TestClient, slug: str) -> dict[str, Any]:
    response = client.get(f"/api/v1/products/{slug}")
    assert response.status_code == 200, response.text
    return response.json()


def place_order(
    client: TestClient,
    headers: dict[str, str],
    items: list[dict[str, int]],
    *,
    address_id: int | None = None,
    fulfillment_type: str = "DELIVERY",
    payment_method: str = "CASH",
    expected_status: int = 201,
    **extra: Any,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "items": items,
        "fulfillment_type": fulfillment_type,
        "payment_method": payment_method,
        **extra,
    }
    if address_id is not None:
        payload["address_id"] = address_id
    response = client.post("/api/v1/orders", json=payload, headers=headers)
    assert response.status_code == expected_status, response.text
    return response.json()


def create_user(
    client: TestClient,
    admin_headers: dict[str, str],
    *,
    email: str,
    role: str,
    name: str = "Usuario Interno",
    password: str = "Interno123!",
) -> dict[str, Any]:
    response = client.post(
        "/api/v1/admin/users",
        json={"name": name, "email": email, "password": password, "role": role},
        headers=admin_headers,
    )
    assert response.status_code == 201, response.text
    return response.json()
