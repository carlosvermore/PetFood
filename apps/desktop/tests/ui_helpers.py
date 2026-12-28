"""Utilidades para las pruebas de interfaz: crean datos reales a través de la API."""

from __future__ import annotations

import uuid

import httpx


def api_url(server, path: str) -> str:
    return f"{server.local_base}/api/v1{path}"


def register_customer(
    server,
    *,
    name: str = "Cliente Prueba",
    email: str = "cliente@petfood.com",
    password: str = "Cliente1234!",
    phone: str = "3001234567",
) -> tuple[str, dict]:
    response = httpx.post(
        api_url(server, "/auth/register"),
        json={"name": name, "email": email, "phone": phone, "password": password},
        timeout=10,
    )
    response.raise_for_status()
    pair = response.json()
    return pair["access_token"], pair["user"]


def create_order(
    server,
    token: str,
    *,
    product_id: int = 1,
    quantity: int = 1,
    fulfillment: str = "DELIVERY",
    payment: str = "CASH",
    notes: str | None = "Entregar en la tarde",
) -> dict:
    headers = {"Authorization": f"Bearer {token}"}
    payload: dict = {
        "items": [{"product_id": product_id, "quantity": quantity}],
        "fulfillment_type": fulfillment,
        "payment_method": payment,
        "notes": notes,
        "client_order_id": f"ui-test-{uuid.uuid4().hex[:16]}",
    }
    if fulfillment == "DELIVERY":
        address = httpx.post(
            api_url(server, "/addresses"),
            headers=headers,
            json={
                "label": "Casa",
                "recipient_name": "Cliente Prueba",
                "phone": "3001234567",
                "line1": "Calle 10 # 20-30",
                "city": "Bogotá",
                "notes": "Portón azul",
                "is_default": True,
            },
            timeout=10,
        )
        address.raise_for_status()
        payload["address_id"] = address.json()["id"]
    response = httpx.post(api_url(server, "/orders"), headers=headers, json=payload, timeout=10)
    response.raise_for_status()
    return response.json()


def create_staff(
    admin_api, *, name: str = "Empleado Uno", email: str = "staff@petfood.com"
) -> dict:
    return admin_api.post(
        "/admin/users",
        {
            "name": name,
            "email": email,
            "phone": "3100000000",
            "role": "STAFF",
            "password": "Staff1234!",
        },
    )
