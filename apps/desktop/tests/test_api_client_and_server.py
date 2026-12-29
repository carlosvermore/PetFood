"""Pruebas del cliente HTTP, del servidor embebido y su integración con la API."""

from __future__ import annotations

import json
import socket
import sys
from pathlib import Path

import httpx
import pytest
from petfood_api.config import Settings
from petfood_desktop.api_client import ApiClientError, DesktopApi
from petfood_desktop.bootstrap import create_first_admin, get_setup_state
from petfood_desktop.server import RING_HANDLER, ApiServer, setup_logging

ADMIN_USER = {
    "id": 1,
    "name": "Admin Prueba",
    "email": "admin@petfood.test",
    "phone": None,
    "role": "ADMIN",
    "is_active": True,
    "created_at": "2026-01-01T00:00:00Z",
    "last_login_at": None,
}


def _json(body: object, status: int = 200, headers: dict[str, str] | None = None) -> httpx.Response:
    return httpx.Response(
        status, json=body, headers={"Content-Type": "application/json", **(headers or {})}
    )


def _api_with_handler(handler) -> DesktopApi:
    return DesktopApi("http://localhost:8000", transport=httpx.MockTransport(handler))


def test_login_stores_tokens_and_sends_bearer():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/api/v1/auth/login":
            body = json.loads(request.content)
            assert body == {"email": "admin@petfood.com", "password": "Admin1234!"}
            return _json(
                {
                    "access_token": "acc-1",
                    "refresh_token": "ref-1",
                    "token_type": "bearer",
                    "expires_in": 900,
                    "user": ADMIN_USER,
                }
            )
        if request.url.path == "/api/v1/admin/dashboard":
            assert request.headers["Authorization"] == "Bearer acc-1"
            return _json({"orders_open": 2})
        raise AssertionError(f"Ruta inesperada: {request.url}")

    api = _api_with_handler(handler)
    user = api.login(" admin@petfood.com ", "Admin1234!")
    assert user["role"] == "ADMIN"
    assert api.is_authenticated and api.is_admin
    assert api.get("/admin/dashboard") == {"orders_open": 2}
    api.close()


def test_401_triggers_refresh_and_retry():
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.url.path == "/api/v1/orders":
            if request.headers.get("Authorization") == "Bearer nuevo":
                return _json([])
            return _json({"error": {"code": "unauthorized", "message": "Token expirado"}}, 401)
        if request.url.path == "/api/v1/auth/refresh":
            return _json(
                {
                    "access_token": "nuevo",
                    "refresh_token": "refresh-2",
                    "token_type": "bearer",
                    "expires_in": 900,
                    "user": ADMIN_USER,
                }
            )
        raise AssertionError(request.url)

    api = _api_with_handler(handler)
    api._store_tokens({"access_token": "viejo", "refresh_token": "refresh-1", "user": ADMIN_USER})
    assert api.get("/orders") == []
    assert calls == [
        ("GET", "/api/v1/orders"),
        ("POST", "/api/v1/auth/refresh"),
        ("GET", "/api/v1/orders"),
    ]
    api.close()


def test_error_envelope_maps_field_errors_and_network_errors():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/auth/login":
            return _json(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Revisa los campos",
                        "details": [{"field": "email", "message": "Correo inválido"}],
                    }
                },
                422,
            )
        raise httpx.ConnectError("sin conexión", request=request)

    api = _api_with_handler(handler)
    with pytest.raises(ApiClientError) as exc_info:
        api.login("mal@correo.com", "x")
    error = exc_info.value
    assert error.status == 422 and error.message == "Revisa los campos"
    assert error.field_errors == {"email": "Correo inválido"}

    api._store_tokens({"access_token": "a", "refresh_token": "b", "user": ADMIN_USER})
    with pytest.raises(ApiClientError) as network_exc:
        api.get("/products")
    assert network_exc.value.status == 0
    assert network_exc.value.code == "network_error"
    api.close()


def test_download_parses_filename_and_csv():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["date_from"] == "2026-01-01"
        assert "date_to" not in request.url.params
        return httpx.Response(
            200,
            content=b"codigo,total\nPF-2026-000001,45000\n",
            headers={
                "Content-Type": "text/csv; charset=utf-8",
                "Content-Disposition": 'attachment; filename="petfood-ventas-20260101.csv"',
            },
        )

    api = _api_with_handler(handler)
    api._store_tokens({"access_token": "a", "refresh_token": "b", "user": ADMIN_USER})
    content, filename = api.download_sales_csv("2026-01-01", None)
    assert filename == "petfood-ventas-20260101.csv"
    assert b"PF-2026-000001" in content
    api.close()


def test_upload_image_uses_multipart(tmp_path: Path):
    image = tmp_path / "foto.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\ncontenido")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/admin/products/5/image"
        assert request.headers["content-type"].startswith("multipart/form-data")
        assert b"filename" in request.content
        return _json({"id": 5})

    api = _api_with_handler(handler)
    api._store_tokens({"access_token": "a", "refresh_token": "b", "user": ADMIN_USER})
    assert api.upload_product_image(5, image) == {"id": 5}
    api.close()


def test_logout_revokes_and_clears_tokens():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/auth/logout"
        return httpx.Response(204)

    api = _api_with_handler(handler)
    api._store_tokens({"access_token": "a", "refresh_token": "b", "user": ADMIN_USER})
    api.logout()
    assert not api.is_authenticated
    api.close()


# ---------------------------------------------------------------------------
# Servidor real en un hilo
# ---------------------------------------------------------------------------


def test_embedded_server_starts_serves_and_stops(desktop_settings: Settings):
    setup_logging(desktop_settings)
    RING_HANDLER.clear()
    server = ApiServer(desktop_settings)
    assert server.start(timeout=30), server.last_error
    assert server.is_running
    try:
        response = httpx.get(f"{server.local_base}/api/v1/health", timeout=5)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

        # La SPA construida se sirve junto con la API.
        home = httpx.get(f"{server.local_base}/", timeout=5)
        assert home.status_code == 200
        assert "text/html" in home.headers["content-type"]

        # La API exige autenticación para rutas administrativas.
        unauthorized = httpx.get(f"{server.local_base}/api/v1/admin/dashboard", timeout=5)
        assert unauthorized.status_code == 401

        state = server.active_urls()
        assert state["running"] is True
        assert state["port"] == desktop_settings.port
    finally:
        server.stop()
    assert not server.is_running
    log_file = desktop_settings.log_dir / "petfood.log"
    assert log_file.is_file()
    assert any("iniciado" in line.lower() for line in RING_HANDLER.lines())


def test_embedded_server_starts_without_console_streams(
    desktop_settings: Settings, monkeypatch: pytest.MonkeyPatch
):
    """Regresión: el ejecutable de ventana no tiene sys.stdout/sys.stderr (son None)."""
    RING_HANDLER.clear()
    server = ApiServer(desktop_settings)
    with monkeypatch.context() as patch:
        patch.setattr(sys, "stdout", None)
        patch.setattr(sys, "stderr", None)
        started = server.start(timeout=30)
    assert started, server.last_error
    assert server.is_running
    try:
        response = httpx.get(f"{server.local_base}/api/v1/health", timeout=5)
        assert response.status_code == 200
    finally:
        server.stop()
    log_content = (desktop_settings.log_dir / "petfood.log").read_text(encoding="utf-8")
    assert "servidor api iniciado" in log_content.lower()
    assert any("iniciado" in line.lower() for line in RING_HANDLER.lines())


def test_embedded_server_captures_startup_exception(
    desktop_settings: Settings, monkeypatch: pytest.MonkeyPatch
):
    RING_HANDLER.clear()
    server = ApiServer(desktop_settings)

    def fail_create_app(_settings: Settings):
        raise RuntimeError("fallo simulado de arranque")

    monkeypatch.setattr("petfood_desktop.server.create_app", fail_create_app)
    assert server.start(timeout=5) is False
    assert server.is_running is False
    assert server.last_error and "fallo simulado de arranque" in server.last_error
    log_content = (desktop_settings.log_dir / "petfood.log").read_text(encoding="utf-8")
    assert "RuntimeError" in log_content
    assert "fallo simulado de arranque" in log_content
    assert any("fallo simulado" in line for line in RING_HANDLER.lines())


def test_embedded_server_reports_busy_port(desktop_settings: Settings):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as blocker:
        blocker.bind(("127.0.0.1", desktop_settings.port))
        blocker.listen(1)
        server = ApiServer(desktop_settings)
        started = server.start(timeout=10)
        assert started is False
        assert server.is_running is False
        assert server.last_error and str(desktop_settings.port) in server.last_error


def test_server_restart_and_auth_flow(desktop_settings: Settings):
    server = ApiServer(desktop_settings)
    assert server.start(timeout=30), server.last_error
    try:
        assert server.restart(timeout=30), server.last_error
        api = DesktopApi(server.local_base)
        try:
            with pytest.raises(ApiClientError) as bad:
                api.login("admin@petfood.com", "ClaveIncorrecta1!")
            assert bad.value.status == 401

            user = api.login("admin@petfood.com", "Admin1234!")
            assert user["email"] == "admin@petfood.com"
            dashboard = api.get("/admin/dashboard")
            assert dashboard["orders_total"] == 0

            created = api.post(
                "/orders",
                {
                    "items": [{"product_id": 1, "quantity": 2}],
                    "fulfillment_type": "PICKUP",
                    "payment_method": "CASH",
                    "client_order_id": "desktop-test-0001",
                },
            )
            assert created["status"] == "PENDING"
            assert created["code"].startswith("PF-")

            updated = api.post(
                f"/admin/orders/{created['id']}/status",
                {"status": "CONFIRMED", "note": "Confirmado desde escritorio"},
            )
            assert updated["status"] == "CONFIRMED"
            confirmed = api.post(f"/admin/orders/{created['id']}/status", {"status": "CANCELLED"})
            assert confirmed["status"] == "CANCELLED"

            csv_bytes, filename = api.download_sales_csv(None, None)
            assert filename.endswith(".csv")
            assert created["code"].encode() in csv_bytes
        finally:
            api.close()
    finally:
        server.stop()


def test_first_run_settings_requires_admin_creation(uninitialized_settings: Settings):
    server = ApiServer(uninitialized_settings)
    assert server.start(timeout=30), server.last_error
    try:
        api = DesktopApi(server.local_base)
        try:
            with pytest.raises(ApiClientError) as exc_info:
                api.login("admin@petfood.com", "Admin1234!")
            assert exc_info.value.status == 401
        finally:
            api.close()
        created = create_first_admin(
            uninitialized_settings,
            name="Dueña PetFood",
            email="duena@petfood.com",
            password="Dueña1234!",
            store_name="PetFood",
        )
        assert created["role"] == "ADMIN"
        api = DesktopApi(server.local_base)
        try:
            user = api.login("duena@petfood.com", "Dueña1234!")
            assert user["role"] == "ADMIN"
            settings_public = api.get("/settings/public")
            assert settings_public["store_name"] == "PetFood"
        finally:
            api.close()
    finally:
        server.stop()


def test_first_run_with_demo_data_shows_showcase_content(uninitialized_settings: Settings):
    # Antes de crear el administrador la base solo tiene catalogo (sin clientes ni pedidos)
    assert get_setup_state(uninitialized_settings)["user_count"] == 0
    create_first_admin(
        uninitialized_settings,
        name="Dueña PetFood",
        email="duena@petfood.com",
        password="Dueña1234!",
        store_name="PetFood",
    )
    demo_settings = uninitialized_settings.model_copy(update={"seed_demo_data": True})
    server = ApiServer(demo_settings)
    assert server.start(timeout=40), server.last_error
    try:
        api = DesktopApi(server.local_base)
        try:
            api.login("duena@petfood.com", "Dueña1234!")
            dash = api.get("/admin/dashboard")
            assert dash["orders_total"] == 11
            assert dash["orders_open"] == 5
            assert dash["customers_count"] == 3
            assert dash["low_stock_count"] == 1
            assert dash["revenue_today_cents"] == 102700
            orders = api.get("/admin/orders", {"limit": 50})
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
            customers = api.get("/admin/customers")
            assert {customer["email"] for customer in customers} == {
                "laura.gomez@petfood.com",
                "carlos.ramirez@petfood.com",
                "maria.lopez@petfood.com",
            }
        finally:
            api.close()
        customer_api = DesktopApi(server.local_base)
        try:
            customer = customer_api.login("laura.gomez@petfood.com", "Cliente1234!")
            assert customer["role"] == "CUSTOMER"
            assert len(customer_api.get("/orders")) == 4
        finally:
            customer_api.close()
    finally:
        server.stop()

    # Reiniciar el servidor no duplica los datos de demostracion
    server2 = ApiServer(demo_settings)
    assert server2.start(timeout=40), server2.last_error
    try:
        api = DesktopApi(server2.local_base)
        try:
            api.login("duena@petfood.com", "Dueña1234!")
            assert api.get("/admin/dashboard")["orders_total"] == 11
        finally:
            api.close()
    finally:
        server2.stop()
