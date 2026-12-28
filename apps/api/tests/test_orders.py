"""Pruebas del flujo de pedidos, maquina de estados, tablero y reportes."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from tests.helpers import (
    admin_login,
    bearer,
    create_address,
    create_user,
    find_product,
    place_order,
    register_customer,
)


def _delivery_customer(
    client: TestClient, email: str = "pedidos@example.com"
) -> tuple[dict, dict[str, str], dict]:
    tokens = register_customer(client, email=email, name="Laura Gomez")
    headers = bearer(tokens)
    address = create_address(client, headers)
    return tokens, headers, address


def test_create_delivery_order_atomic_stock_and_totals(client: TestClient) -> None:
    _, headers, address = _delivery_customer(client)
    adult = find_product(client, "adulto-premium-res-4kg")
    snacks = find_product(client, "snacks-dentales-perro-180g")
    assert adult["stock"] == 24 and snacks["stock"] == 40

    order = place_order(
        client,
        headers,
        [
            {"product_id": adult["id"], "quantity": 2},
            {"product_id": snacks["id"], "quantity": 1},
            {"product_id": adult["id"], "quantity": 1},
        ],
        address_id=address["id"],
        payment_method="TRANSFER",
        notes="Llamar al llegar",
    )
    assert order["code"].startswith("PF-")
    assert order["status"] == "PENDING"
    assert order["payment_status"] == "PENDING"
    assert order["payment_method"] == "TRANSFER"
    assert order["fulfillment_type"] == "DELIVERY"
    assert order["subtotal_cents"] == 3 * 89900 + 16900
    assert order["delivery_fee_cents"] == 5000
    assert order["total_cents"] == 286600 + 5000
    assert order["item_count"] == 4
    assert len(order["items"]) == 2
    assert order["address_recipient"] == "Laura Gomez"
    assert order["address_line1"] == "Carrera 45 # 12-34"
    assert order["customer"]["email"] == "pedidos@example.com"
    assert [event["to_status"] for event in order["history"]] == ["PENDING"]
    assert order["history"][0]["from_status"] is None

    assert find_product(client, "adulto-premium-res-4kg")["stock"] == 21
    assert find_product(client, "adulto-premium-res-4kg")["units_sold"] == 3
    assert find_product(client, "snacks-dentales-perro-180g")["stock"] == 39

    mine = client.get("/api/v1/orders", headers=headers).json()
    assert len(mine) == 1 and mine[0]["id"] == order["id"]
    detail = client.get(f"/api/v1/orders/{order['id']}", headers=headers)
    assert detail.status_code == 200 and detail.json()["code"] == order["code"]


def test_idempotent_order_creation(client: TestClient) -> None:
    _, headers, address = _delivery_customer(client, email="idem@example.com")
    product = find_product(client, "adulto-premium-res-4kg")
    payload = [{"product_id": product["id"], "quantity": 2}]
    first = place_order(
        client, headers, payload, address_id=address["id"], client_order_id="idempotencia-0001"
    )
    second = place_order(
        client, headers, payload, address_id=address["id"], client_order_id="idempotencia-0001"
    )
    assert first["id"] == second["id"]
    assert first["code"] == second["code"]
    assert find_product(client, "adulto-premium-res-4kg")["stock"] == 22
    assert len(client.get("/api/v1/orders", headers=headers).json()) == 1


def test_order_validation_stock_and_rollback(client: TestClient) -> None:
    _, headers, address = _delivery_customer(client, email="validacion@example.com")
    adult = find_product(client, "adulto-premium-res-4kg")
    low = find_product(client, "gato-esterilizado-pollo-1-5kg")

    no_address = client.post(
        "/api/v1/orders",
        json={
            "items": [{"product_id": adult["id"], "quantity": 1}],
            "fulfillment_type": "DELIVERY",
        },
        headers=headers,
    )
    assert no_address.status_code == 400
    assert "direccion" in no_address.json()["error"]["message"].lower()

    # El primer producto tiene stock suficiente, el segundo no: todo debe revertirse.
    insufficient = client.post(
        "/api/v1/orders",
        json={
            "items": [
                {"product_id": adult["id"], "quantity": 2},
                {"product_id": low["id"], "quantity": 7},
            ],
            "fulfillment_type": "DELIVERY",
            "address_id": address["id"],
        },
        headers=headers,
    )
    assert insufficient.status_code == 409
    assert insufficient.json()["error"]["code"] == "conflict"
    assert find_product(client, "adulto-premium-res-4kg")["stock"] == 24
    assert find_product(client, "gato-esterilizado-pollo-1-5kg")["stock"] == 6
    assert client.get("/api/v1/orders", headers=headers).json() == []

    empty = client.post(
        "/api/v1/orders",
        json={"items": [], "fulfillment_type": "PICKUP"},
        headers=headers,
    )
    assert empty.status_code == 422
    too_many = client.post(
        "/api/v1/orders",
        json={
            "items": [
                {"product_id": adult["id"], "quantity": 60},
                {"product_id": adult["id"], "quantity": 50},
            ],
            "fulfillment_type": "PICKUP",
        },
        headers=headers,
    )
    assert too_many.status_code == 400

    # No se puede usar la direccion de otro cliente.
    _, other_headers, _ = _delivery_customer(client, email="otro@example.com")
    foreign = client.post(
        "/api/v1/orders",
        json={
            "items": [{"product_id": adult["id"], "quantity": 1}],
            "fulfillment_type": "DELIVERY",
            "address_id": address["id"],
        },
        headers=other_headers,
    )
    assert foreign.status_code == 400


def test_pickup_order_has_no_delivery_fee(client: TestClient) -> None:
    tokens = register_customer(client, email="recoger@example.com")
    headers = bearer(tokens)
    product = find_product(client, "pate-pavo-gato-85g")
    order = place_order(
        client, headers, [{"product_id": product["id"], "quantity": 3}], fulfillment_type="PICKUP"
    )
    assert order["delivery_fee_cents"] == 0
    assert order["subtotal_cents"] == order["total_cents"] == 3 * 4900
    assert order["address_line1"] is None


def test_customer_cancel_restores_stock_and_ownership(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    _, headers, address = _delivery_customer(client, email="cancelar@example.com")
    _, other_headers, _ = _delivery_customer(client, email="ajeno@example.com")
    adult = find_product(client, "adulto-premium-res-4kg")
    order = place_order(
        client, headers, [{"product_id": adult["id"], "quantity": 3}], address_id=address["id"]
    )
    assert find_product(client, "adulto-premium-res-4kg")["stock"] == 21
    assert find_product(client, "adulto-premium-res-4kg")["units_sold"] == 3

    # Otro cliente no puede ver ni cancelar el pedido.
    assert client.get(f"/api/v1/orders/{order['id']}", headers=other_headers).status_code == 404
    assert (
        client.post(f"/api/v1/orders/{order['id']}/cancel", headers=other_headers).status_code
        == 404
    )

    cancelled = client.post(
        f"/api/v1/orders/{order['id']}/cancel",
        json={"reason": "Cambie de opinion"},
        headers=headers,
    )
    assert cancelled.status_code == 200
    body = cancelled.json()
    assert body["status"] == "CANCELLED"
    assert body["cancellation_reason"] == "Cambie de opinion"
    assert body["cancelled_at"] is not None
    assert [event["to_status"] for event in body["history"]] == ["PENDING", "CANCELLED"]
    assert find_product(client, "adulto-premium-res-4kg")["stock"] == 24
    assert find_product(client, "adulto-premium-res-4kg")["units_sold"] == 0

    again = client.post(f"/api/v1/orders/{order['id']}/cancel", headers=headers)
    assert again.status_code == 409

    movements = client.get(
        f"/api/v1/admin/inventory/movements?product_id={adult['id']}", headers=admin_headers
    ).json()
    assert [m["reason"] for m in movements] == ["ORDER_CANCELLED", "ORDER_CREATED", "SEED"]
    assert movements[0]["delta"] == 3 and movements[0]["stock_after"] == 24


def test_admin_delivery_flow_and_invalid_transitions(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    _, headers, address = _delivery_customer(client, email="flujo@example.com")
    product = find_product(client, "cachorro-pollo-arroz-2kg")
    order = place_order(
        client, headers, [{"product_id": product["id"], "quantity": 2}], address_id=address["id"]
    )
    order_id = order["id"]

    assert (
        client.post(
            f"/api/v1/admin/orders/{order_id}/status", json={"status": "CONFIRMED"}, headers=headers
        ).status_code
        == 403
    )
    jump = client.post(
        f"/api/v1/admin/orders/{order_id}/status", json={"status": "READY"}, headers=admin_headers
    )
    assert jump.status_code == 409
    same_state = client.post(
        f"/api/v1/admin/orders/{order_id}/status", json={"status": "PENDING"}, headers=admin_headers
    )
    assert same_state.status_code == 409
    unknown = client.post(
        f"/api/v1/admin/orders/{order_id}/status", json={"status": "ENVIADO"}, headers=admin_headers
    )
    assert unknown.status_code == 422

    # El pedido sigue PENDING tras los intentos fallidos.
    assert (
        client.get(f"/api/v1/admin/orders/{order_id}", headers=admin_headers).json()["status"]
        == "PENDING"
    )

    for target in ("CONFIRMED", "PREPARING", "READY"):
        response = client.post(
            f"/api/v1/admin/orders/{order_id}/status",
            json={"status": target, "note": f"Paso {target}"},
            headers=admin_headers,
        )
        assert response.status_code == 200, response.text
    ready = client.get(f"/api/v1/admin/orders/{order_id}", headers=admin_headers).json()
    assert ready["confirmed_at"] is not None and ready["ready_at"] is not None

    # Un pedido a domicilio no puede entregarse directo desde READY.
    direct_delivery = client.post(
        f"/api/v1/admin/orders/{order_id}/status",
        json={"status": "DELIVERED"},
        headers=admin_headers,
    )
    assert direct_delivery.status_code == 409

    on_way = client.post(
        f"/api/v1/admin/orders/{order_id}/status",
        json={"status": "OUT_FOR_DELIVERY"},
        headers=admin_headers,
    )
    assert on_way.status_code == 200
    cannot_cancel = client.post(
        f"/api/v1/admin/orders/{order_id}/status",
        json={"status": "CANCELLED"},
        headers=admin_headers,
    )
    assert cannot_cancel.status_code == 409

    delivered = client.post(
        f"/api/v1/admin/orders/{order_id}/status",
        json={"status": "DELIVERED"},
        headers=admin_headers,
    )
    assert delivered.status_code == 200
    final = delivered.json()
    assert final["status"] == "DELIVERED"
    assert final["payment_status"] == "PAID"
    assert final["delivered_at"] is not None
    assert [event["to_status"] for event in final["history"]] == [
        "PENDING",
        "CONFIRMED",
        "PREPARING",
        "READY",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
    ]
    paid_again = client.post(f"/api/v1/admin/orders/{order_id}/payment", headers=admin_headers)
    assert paid_again.status_code == 409
    terminal = client.post(
        f"/api/v1/admin/orders/{order_id}/status",
        json={"status": "CANCELLED"},
        headers=admin_headers,
    )
    assert terminal.status_code == 409


def test_pickup_flow_and_paid_cancellation_refund(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    tokens = register_customer(client, email="recogida@example.com")
    headers = bearer(tokens)
    product = find_product(client, "atun-liofilizado-gatos-50g")
    pickup = place_order(
        client, headers, [{"product_id": product["id"], "quantity": 4}], fulfillment_type="PICKUP"
    )
    pickup_id = pickup["id"]
    for target in ("CONFIRMED", "PREPARING", "READY"):
        assert (
            client.post(
                f"/api/v1/admin/orders/{pickup_id}/status",
                json={"status": target},
                headers=admin_headers,
            ).status_code
            == 200
        )
    assert find_product(client, "atun-liofilizado-gatos-50g")["stock"] == 26

    wrong_route = client.post(
        f"/api/v1/admin/orders/{pickup_id}/status",
        json={"status": "OUT_FOR_DELIVERY"},
        headers=admin_headers,
    )
    assert wrong_route.status_code == 409
    picked_up = client.post(
        f"/api/v1/admin/orders/{pickup_id}/status",
        json={"status": "DELIVERED"},
        headers=admin_headers,
    )
    assert picked_up.status_code == 200
    assert picked_up.json()["payment_status"] == "PAID"

    # Pedido con transferencia: se marca pagado, luego se cancela y queda reembolsado.
    second = place_order(
        client,
        headers,
        [{"product_id": product["id"], "quantity": 2}],
        fulfillment_type="PICKUP",
        payment_method="TRANSFER",
    )
    second_id = second["id"]
    paid = client.post(
        f"/api/v1/admin/orders/{second_id}/payment",
        json={"note": "Transferencia verificada"},
        headers=admin_headers,
    )
    assert paid.status_code == 200 and paid.json()["payment_status"] == "PAID"
    assert (
        client.post(f"/api/v1/admin/orders/{second_id}/payment", headers=admin_headers).status_code
        == 409
    )
    cancelled = client.post(
        f"/api/v1/admin/orders/{second_id}/status",
        json={"status": "CANCELLED", "note": "Sin stock para despacho"},
        headers=admin_headers,
    )
    assert cancelled.status_code == 200
    body = cancelled.json()
    assert body["status"] == "CANCELLED" and body["payment_status"] == "REFUNDED"
    assert body["cancellation_reason"] == "Sin stock para despacho"
    assert (
        find_product(client, "atun-liofilizado-gatos-50g")["stock"] == 26
    )  # 30 - 4 (entregado) - 2 + 2 (cancelado)

    # El cliente no puede cancelar un pedido ya confirmado.
    third = place_order(
        client, headers, [{"product_id": product["id"], "quantity": 1}], fulfillment_type="PICKUP"
    )
    client.post(
        f"/api/v1/admin/orders/{third['id']}/status",
        json={"status": "CONFIRMED"},
        headers=admin_headers,
    )
    assert client.post(f"/api/v1/orders/{third['id']}/cancel", headers=headers).status_code == 409


def test_admin_orders_list_filters_customers_dashboard_and_csv(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    _, headers, address = _delivery_customer(client, email="reportes@example.com")
    adult = find_product(client, "adulto-premium-res-4kg")
    cheap = find_product(client, "pate-pavo-gato-85g")
    delivered = place_order(
        client,
        headers,
        [{"product_id": adult["id"], "quantity": 2}, {"product_id": cheap["id"], "quantity": 1}],
        address_id=address["id"],
    )
    cancelled = place_order(
        client, headers, [{"product_id": adult["id"], "quantity": 1}], address_id=address["id"]
    )
    client.post(f"/api/v1/orders/{cancelled['id']}/cancel", headers=headers)
    for target in ("CONFIRMED", "PREPARING", "READY", "OUT_FOR_DELIVERY", "DELIVERED"):
        client.post(
            f"/api/v1/admin/orders/{delivered['id']}/status",
            json={"status": target},
            headers=admin_headers,
        )

    pending = place_order(
        client, headers, [{"product_id": cheap["id"], "quantity": 2}], address_id=address["id"]
    )

    all_orders = client.get("/api/v1/admin/orders", headers=admin_headers).json()
    assert len(all_orders) == 3
    pending_only = client.get(
        "/api/v1/admin/orders", params={"status": "PENDING"}, headers=admin_headers
    ).json()
    assert [o["id"] for o in pending_only] == [pending["id"]]
    search = client.get(
        "/api/v1/admin/orders", params={"q": "reportes@example"}, headers=admin_headers
    ).json()
    assert len(search) == 3
    code_search = client.get(
        "/api/v1/admin/orders", params={"q": delivered["code"]}, headers=admin_headers
    ).json()
    assert [o["id"] for o in code_search] == [delivered["id"]]

    customers = client.get("/api/v1/admin/customers", headers=admin_headers).json()
    assert len(customers) == 1
    assert customers[0]["order_count"] == 3
    assert customers[0]["total_spent_cents"] == delivered["total_cents"]
    assert (
        client.get(
            "/api/v1/admin/customers", params={"q": "noexiste"}, headers=admin_headers
        ).json()
        == []
    )

    dashboard = client.get("/api/v1/admin/dashboard", headers=admin_headers).json()
    assert dashboard["revenue_today_cents"] == delivered["total_cents"]
    assert dashboard["revenue_30d_cents"] == delivered["total_cents"]
    assert dashboard["orders_today"] == 3
    assert dashboard["orders_total"] == 3
    assert dashboard["orders_open"] == 1
    assert dashboard["customers_count"] == 1
    assert dashboard["active_products"] == 10
    assert dashboard["low_stock_count"] == 1
    status_map = {item["status"]: item["count"] for item in dashboard["orders_by_status"]}
    assert (
        status_map["DELIVERED"] == 1 and status_map["CANCELLED"] == 1 and status_map["PENDING"] == 1
    )
    assert len(dashboard["orders_by_status"]) == 7
    top_products = {item["name"]: item for item in dashboard["top_products"]}
    # El pedido cancelado no suma unidades ni ingresos.
    assert top_products["Paté de Pavo para Gato 85 g"]["units_sold"] == 3
    assert top_products["Alimento Premium Adulto Res 4 kg"]["units_sold"] == 2
    assert top_products["Alimento Premium Adulto Res 4 kg"]["revenue_cents"] == 2 * 89900
    assert dashboard["top_products"][0]["units_sold"] >= dashboard["top_products"][1]["units_sold"]
    assert len(dashboard["recent_orders"]) == 3
    assert len(dashboard["sales_last_7_days"]) == 7
    assert (
        sum(day["revenue_cents"] for day in dashboard["sales_last_7_days"])
        == delivered["total_cents"]
    )

    csv_response = client.get("/api/v1/admin/reports/sales.csv", headers=admin_headers)
    assert csv_response.status_code == 200
    assert csv_response.headers["content-type"].startswith("text/csv")
    assert "attachment" in csv_response.headers["content-disposition"]
    text = csv_response.content.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    assert len(rows) == 3
    assert rows[0]["codigo"] == delivered["code"]
    assert rows[0]["estado"] == "DELIVERED" and rows[0]["estado_pago"] == "PAID"
    assert rows[0]["total"] == str(delivered["total_cents"])
    assert rows[0]["moneda"] == "COP"
    assert rows[0]["unidades"] == "3"

    today = datetime.now(UTC).date()
    filtered = client.get(
        "/api/v1/admin/reports/sales.csv",
        params={"date_from": today.isoformat(), "date_to": today.isoformat()},
        headers=admin_headers,
    )
    assert len(list(csv.DictReader(io.StringIO(filtered.content.decode("utf-8-sig"))))) == 3
    future = (datetime.now(UTC) + timedelta(days=5)).date().isoformat()
    empty = client.get(
        "/api/v1/admin/reports/sales.csv",
        params={"date_from": future},
        headers=admin_headers,
    )
    assert list(csv.DictReader(io.StringIO(empty.content.decode("utf-8-sig")))) == []
    invalid = client.get(
        "/api/v1/admin/reports/sales.csv",
        params={"date_from": future, "date_to": today.isoformat()},
        headers=admin_headers,
    )
    assert invalid.status_code == 400


def test_store_settings_control_checkout_and_public_view(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    _, headers, address = _delivery_customer(client, email="ajustes@example.com")
    current = client.get("/api/v1/admin/settings", headers=admin_headers).json()
    product = find_product(client, "pate-pavo-gato-85g")

    updated_payload = {
        **current,
        "delivery_enabled": False,
        "pickup_enabled": True,
        "delivery_fee_cents": 7500,
        "store_name": "PetFood Express",
    }
    updated = client.put("/api/v1/admin/settings", json=updated_payload, headers=admin_headers)
    assert updated.status_code == 200, updated.text
    assert updated.json()["delivery_enabled"] is False
    assert client.get("/api/v1/settings/public").json()["store_name"] == "PetFood Express"

    delivery = client.post(
        "/api/v1/orders",
        json={
            "items": [{"product_id": product["id"], "quantity": 1}],
            "fulfillment_type": "DELIVERY",
            "address_id": address["id"],
        },
        headers=headers,
    )
    assert delivery.status_code == 400
    pickup = place_order(
        client, headers, [{"product_id": product["id"], "quantity": 1}], fulfillment_type="PICKUP"
    )
    assert pickup["total_cents"] == 4900  # sin recargo de envio

    neither = client.put(
        "/api/v1/admin/settings",
        json={**updated_payload, "pickup_enabled": False},
        headers=admin_headers,
    )
    assert neither.status_code == 422
    bad_email = client.put(
        "/api/v1/admin/settings",
        json={**updated_payload, "email": "correo-invalido"},
        headers=admin_headers,
    )
    assert bad_email.status_code == 422


def test_admin_user_management_rules(client: TestClient, admin_headers: dict[str, str]) -> None:
    staff = create_user(
        client, admin_headers, email="empleado2@example.com", role="STAFF", name="Empleado Dos"
    )
    duplicate = client.post(
        "/api/v1/admin/users",
        json={
            "name": "Duplicado",
            "email": "EMPLEADO2@example.com",
            "password": "Interno123!",
            "role": "STAFF",
        },
        headers=admin_headers,
    )
    assert duplicate.status_code == 409

    updated = client.patch(
        f"/api/v1/admin/users/{staff['id']}",
        json={"name": "Empleado Actualizado", "role": "ADMIN", "new_password": "NuevaClave123"},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["role"] == "ADMIN"
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "empleado2@example.com", "password": "Interno123!"}
        ).status_code
        == 401
    )
    promoted = admin_login(client, "empleado2@example.com", "NuevaClave123")
    assert promoted["user"]["role"] == "ADMIN"

    # Un administrador no puede degradarse ni desactivarse a si mismo.
    admin_id = client.get("/api/v1/auth/me", headers=admin_headers).json()["id"]
    self_role = client.patch(
        f"/api/v1/admin/users/{admin_id}", json={"role": "STAFF"}, headers=admin_headers
    )
    assert self_role.status_code == 400
    self_off = client.patch(
        f"/api/v1/admin/users/{admin_id}", json={"is_active": False}, headers=admin_headers
    )
    assert self_off.status_code == 400

    # El segundo administrador tampoco puede desactivarse a si mismo.
    promoted_headers = bearer(promoted)
    self_deactivate = client.patch(
        f"/api/v1/admin/users/{promoted['user']['id']}",
        json={"is_active": False},
        headers=promoted_headers,
    )
    assert self_deactivate.status_code == 400

    # Un administrador puede desactivar a otro si queda al menos uno activo.
    admin_id = client.get("/api/v1/auth/me", headers=admin_headers).json()["id"]
    deactivate_other = client.patch(
        f"/api/v1/admin/users/{admin_id}", json={"is_active": False}, headers=promoted_headers
    )
    assert deactivate_other.status_code == 200
    assert client.get("/api/v1/auth/me", headers=admin_headers).status_code == 401

    staff_list = client.get(
        "/api/v1/admin/users", params={"role": "STAFF"}, headers=promoted_headers
    ).json()
    assert all(user["role"] == "STAFF" for user in staff_list)
    customers_list = client.get(
        "/api/v1/admin/users", params={"role": "CUSTOMER"}, headers=promoted_headers
    ).json()
    assert customers_list == []
    missing = client.patch(
        "/api/v1/admin/users/99999", json={"name": "Nadie"}, headers=promoted_headers
    )
    assert missing.status_code == 404

    logs = client.get("/api/v1/admin/audit-logs", headers=promoted_headers).json()
    actions = {log["action"] for log in logs}
    assert "user.created" in actions and "user.updated" in actions
    assert all("password" not in (log.get("detail") or {}) for log in logs)
