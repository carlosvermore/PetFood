"""Pruebas de los datos de demostracion que se incluyen por defecto en bases nuevas."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from petfood_api.config import Settings
from petfood_api.demo import (
    DEMO_CUSTOMER_PASSWORD,
    DEMO_CUSTOMERS,
    DEMO_MARKER_EMAIL,
    DEMO_ORDERS,
    DEMO_STAFF,
    DEMO_STAFF_PASSWORD,
)
from petfood_api.main import create_app

TEST_SECRET = "test-secret-key-for-petfood-demo-suite-0123456789"


def _settings(tmp_path: Path, *, seed_demo_data: bool = True) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        web_dir=tmp_path / "no-web",
        jwt_secret=TEST_SECRET,
        seed_default_admin=True,
        seed_demo_data=seed_demo_data,
        login_max_attempts=5,
        login_lock_seconds=300,
    )


def _login(client: TestClient, email: str, password: str):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_demo_flag_is_enabled_by_default():
    assert Settings.model_fields["seed_demo_data"].default is True


def test_demo_data_is_seeded_and_visible_through_api(tmp_path: Path):
    with TestClient(create_app(_settings(tmp_path))) as client:
        # Los clientes, el empleado y el administrador demo pueden iniciar sesion
        for spec in DEMO_CUSTOMERS:
            response = _login(client, spec["email"], DEMO_CUSTOMER_PASSWORD)
            assert response.status_code == 200, response.text
            assert response.json()["user"]["role"] == "CUSTOMER"
        staff = _login(client, DEMO_STAFF["email"], DEMO_STAFF_PASSWORD)
        assert staff.status_code == 200
        assert staff.json()["user"]["role"] == "STAFF"
        admin = _login(client, "admin@petfood.com", "Admin1234!").json()
        headers = {"Authorization": f"Bearer {admin['access_token']}"}

        # El catalogo mantiene los 10 productos y el stock refleja los pedidos y el ajuste manual
        catalog = client.get("/api/v1/products", params={"page_size": 50}).json()
        assert catalog["total"] == 10
        by_slug = {item["slug"]: item for item in catalog["items"]}
        assert by_slug["adulto-premium-res-4kg"]["stock"] == 32
        assert by_slug["gato-esterilizado-pollo-1-5kg"]["stock"] == 5
        assert by_slug["gato-esterilizado-pollo-1-5kg"]["is_low_stock"] is True
        assert by_slug["pate-pavo-gato-85g"]["stock"] == 46

        # Laura (cliente demo) tiene direccion, favoritos y pedidos propios
        laura = _login(client, "laura.gomez@petfood.com", DEMO_CUSTOMER_PASSWORD).json()
        laura_headers = {"Authorization": f"Bearer {laura['access_token']}"}
        laura_orders = client.get("/api/v1/orders", headers=laura_headers).json()
        assert len(laura_orders) == 4
        assert {order["status"] for order in laura_orders} == {"PENDING", "READY", "DELIVERED"}
        favorites = client.get("/api/v1/favorites", headers=laura_headers).json()
        assert {item["slug"] for item in favorites} == {
            "adulto-premium-res-4kg",
            "atun-liofilizado-gatos-50g",
        }
        addresses = client.get("/api/v1/addresses", headers=laura_headers).json()
        assert len(addresses) == 1
        assert addresses[0]["is_default"] is True
        assert addresses[0]["line1"].startswith("Carrera 45")

        # Tablero: 11 pedidos, 5 abiertos, ventas de hoy y de 30 dias, 3 clientes y 1 stock bajo
        dash = client.get("/api/v1/admin/dashboard", headers=headers).json()
        assert dash["orders_total"] == len(DEMO_ORDERS) == 11
        assert dash["orders_open"] == 5
        assert dash["customers_count"] == 3
        assert dash["active_products"] == 10
        assert dash["low_stock_count"] == 1
        assert dash["revenue_today_cents"] == 102700
        assert dash["revenue_30d_cents"] == 468700
        status_counts = {item["status"]: item["count"] for item in dash["orders_by_status"]}
        assert status_counts == {
            "PENDING": 1,
            "CONFIRMED": 1,
            "PREPARING": 1,
            "READY": 1,
            "OUT_FOR_DELIVERY": 1,
            "DELIVERED": 4,
            "CANCELLED": 2,
        }
        assert len(dash["sales_last_7_days"]) == 7
        assert sum(day["orders"] for day in dash["sales_last_7_days"]) == 5
        assert sum(day["revenue_cents"] for day in dash["sales_last_7_days"]) == 468700
        assert dash["recent_orders"] and dash["top_products"]

        # Bandeja administrativa: todos los estados, un reembolso y fechas dentro de la semana
        orders = client.get("/api/v1/admin/orders", params={"limit": 50}, headers=headers).json()
        assert len(orders) == 11
        assert {order["status"] for order in orders} == {
            "PENDING",
            "CONFIRMED",
            "PREPARING",
            "READY",
            "OUT_FOR_DELIVERY",
            "DELIVERED",
            "CANCELLED",
        }
        refunded = [
            order
            for order in orders
            if order["status"] == "CANCELLED" and order["payment_status"] == "REFUNDED"
        ]
        assert len(refunded) == 1
        assert {order["payment_status"] for order in orders} == {"PENDING", "PAID", "REFUNDED"}
        now = datetime.now(UTC)
        created_dates = [datetime.fromisoformat(order["created_at"]) for order in orders]
        assert max(created_dates) <= now
        assert min(created_dates) >= now - timedelta(days=6)

        paid_confirmed = next(
            order
            for order in orders
            if order["status"] == "CONFIRMED" and order["payment_status"] == "PAID"
        )
        assert paid_confirmed["fulfillment_type"] == "PICKUP"
        assert paid_confirmed["payment_method"] == "TRANSFER"
        delivered_delivery = next(
            order
            for order in orders
            if order["status"] == "DELIVERED" and order["fulfillment_type"] == "DELIVERY"
        )
        assert [event["to_status"] for event in delivered_delivery["history"]] == [
            "PENDING",
            "CONFIRMED",
            "PREPARING",
            "READY",
            "OUT_FOR_DELIVERY",
            "DELIVERED",
        ]
        delivered_delivery_dates = [
            datetime.fromisoformat(event["created_at"]) for event in delivered_delivery["history"]
        ]
        assert delivered_delivery_dates == sorted(delivered_delivery_dates)

        # Clientes con estadisticas calculadas sobre pedidos pagados
        customers = client.get("/api/v1/admin/customers", headers=headers).json()
        assert {customer["email"] for customer in customers} == {
            spec["email"] for spec in DEMO_CUSTOMERS
        }
        laura_admin = next(c for c in customers if c["email"] == "laura.gomez@petfood.com")
        assert laura_admin["order_count"] == 4
        assert laura_admin["total_spent_cents"] == 143600

        # Auditoria y movimientos de inventario poblados para la demo
        logs = client.get("/api/v1/admin/audit-logs", params={"limit": 300}, headers=headers).json()
        actions = {log["action"] for log in logs}
        assert {
            "demo.seeded",
            "order.created",
            "order.status_changed",
            "order.payment_marked_paid",
            "order.cancelled_by_customer",
            "inventory.adjusted",
            "auth.registered",
            "user.created",
        }.issubset(actions)
        movements = client.get(
            "/api/v1/admin/inventory/movements", params={"limit": 200}, headers=headers
        ).json()
        reasons = {movement["reason"] for movement in movements}
        assert {"SEED", "ADJUSTMENT", "ORDER_CREATED", "ORDER_CANCELLED"}.issubset(reasons)
        assert any(
            movement["note"] == "Compra a proveedor - factura 1042" for movement in movements
        )


def test_demo_data_is_not_duplicated_on_restart(tmp_path: Path):
    settings = _settings(tmp_path, seed_demo_data=True)
    with TestClient(create_app(settings)) as client:
        token = _login(client, "admin@petfood.com", "Admin1234!").json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        before = client.get("/api/v1/admin/dashboard", headers=headers).json()

    with TestClient(create_app(settings)) as client:
        token = _login(client, "admin@petfood.com", "Admin1234!").json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        after = client.get("/api/v1/admin/dashboard", headers=headers).json()
        product = client.get("/api/v1/products/adulto-premium-res-4kg").json()

    assert before["orders_total"] == after["orders_total"] == 11
    assert before["customers_count"] == after["customers_count"] == 3
    assert after["orders_open"] == 5
    assert after["revenue_today_cents"] == 102700
    assert product["stock"] == 32


def test_demo_data_is_skipped_when_store_already_has_activity(tmp_path: Path):
    with TestClient(create_app(_settings(tmp_path, seed_demo_data=False))) as client:
        created = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Cliente Real",
                "email": "real@petfood.com",
                "password": "Cliente1234!",
            },
        )
        assert created.status_code == 201

    with TestClient(create_app(_settings(tmp_path, seed_demo_data=True))) as client:
        assert _login(client, DEMO_MARKER_EMAIL, DEMO_CUSTOMER_PASSWORD).status_code == 401
        admin = _login(client, "admin@petfood.com", "Admin1234!").json()
        headers = {"Authorization": f"Bearer {admin['access_token']}"}
        dash = client.get("/api/v1/admin/dashboard", headers=headers).json()
        assert dash["orders_total"] == 0
        assert dash["customers_count"] == 1
        orders = client.get("/api/v1/admin/orders", headers=headers).json()
        assert orders == []


def test_demo_data_is_not_seeded_when_disabled(tmp_path: Path):
    with TestClient(create_app(_settings(tmp_path, seed_demo_data=False))) as client:
        admin = _login(client, "admin@petfood.com", "Admin1234!").json()
        headers = {"Authorization": f"Bearer {admin['access_token']}"}
        dash = client.get("/api/v1/admin/dashboard", headers=headers).json()
        assert dash["orders_total"] == 0
        assert dash["customers_count"] == 0
        assert dash["revenue_30d_cents"] == 0
        assert _login(client, DEMO_MARKER_EMAIL, DEMO_CUSTOMER_PASSWORD).status_code == 401
        product = client.get("/api/v1/products/adulto-premium-res-4kg").json()
        assert product["stock"] == 24
