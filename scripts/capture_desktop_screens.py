"""Genera capturas de pantalla de PetFood Hub con datos de demostración (evidencias QA).

Uso: `uv run python scripts/capture_desktop_screens.py`
Las imágenes se guardan en docs/evidencias/desktop/ y la base temporal se elimina al finalizar.
"""

from __future__ import annotations

import os
import sys
import tempfile
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "apps" / "api"))
sys.path.insert(0, str(ROOT / "apps" / "desktop"))

import httpx  # noqa: E402
from petfood_api.config import Settings  # noqa: E402
from petfood_api.models import Order  # noqa: E402
from petfood_desktop.bootstrap import create_first_admin, open_session, prepare_database  # noqa: E402
from petfood_desktop.config import find_available_port  # noqa: E402
from petfood_desktop.main_window import MainWindow  # noqa: E402
from petfood_desktop.server import ApiServer, close_logging  # noqa: E402
from petfood_desktop.theme import STYLESHEET  # noqa: E402
from PySide6.QtGui import QFont, QFontDatabase  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

OUTPUT_DIR = ROOT / "docs" / "evidencias" / "desktop"


def _post(client: httpx.Client, path: str, payload: dict, token: str | None = None) -> dict:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    response = client.post(path, json=payload, headers=headers)
    response.raise_for_status()
    return response.json() if response.content else {}


def seed_demo_data(base_v1: str) -> None:
    """Crea clientes, pedidos en distintos estados y movimientos de inventario."""
    with httpx.Client(base_url=base_v1, timeout=20) as client:
        admin = _post(
            client, "/auth/login", {"email": "admin@petfood.com", "password": "Admin1234!"}
        )
        admin_token = admin["access_token"]

        customers = [
            (
                "Laura Gómez",
                "laura.gomez@example.com",
                "300 555 1122",
                "Carrera 45 # 12-34, apto 302",
                "Bogotá",
            ),
            (
                "Carlos Ramírez",
                "carlos.ramirez@example.com",
                "311 555 3344",
                "Calle 80 # 20-15",
                "Bogotá",
            ),
            (
                "María Fernanda López",
                "maria.lopez@example.com",
                "320 555 5566",
                "Avenida Suba # 110-22",
                "Bogotá",
            ),
        ]
        tokens: dict[str, str] = {}
        for name, email, phone, _, _ in customers:
            pair = _post(
                client,
                "/auth/register",
                {"name": name, "email": email, "phone": phone, "password": "Cliente1234!"},
            )
            tokens[email] = pair["access_token"]

        def address(email: str) -> int:
            name, _, phone, line1, city = next(c for c in customers if c[1] == email)
            created = _post(
                client,
                "/addresses",
                {
                    "label": "Casa",
                    "recipient_name": name,
                    "phone": phone,
                    "line1": line1,
                    "city": city,
                    "notes": "Portón azul, llamar al llegar" if email.startswith("laura") else None,
                    "is_default": True,
                },
                tokens[email],
            )
            return int(created["id"])

        def order(
            email: str,
            items: list[tuple[int, int]],
            *,
            fulfillment: str = "DELIVERY",
            payment: str = "CASH",
            notes: str | None = None,
        ) -> dict:
            payload: dict = {
                "items": [{"product_id": pid, "quantity": qty} for pid, qty in items],
                "fulfillment_type": fulfillment,
                "payment_method": payment,
                "notes": notes,
                "client_order_id": f"demo-{uuid.uuid4().hex[:16]}",
            }
            if fulfillment == "DELIVERY":
                payload["address_id"] = address(email)
            return _post(client, "/orders", payload, tokens[email])

        def transition(order_id: int, status: str, note: str | None = None) -> None:
            _post(
                client,
                f"/admin/orders/{order_id}/status",
                {"status": status, "note": note},
                admin_token,
            )

        def mark_paid(order_id: int, note: str = "Transferencia verificada") -> None:
            _post(client, f"/admin/orders/{order_id}/payment", {"note": note}, admin_token)

        # Pedido en preparación (domicilio, efectivo)
        prep = order(
            "laura.gomez@example.com",
            [(1, 1), (5, 2)],
            payment="CASH",
            notes="Llamar al llegar, el timbre no suena.",
        )
        transition(prep["id"], "CONFIRMED", "Confirmado por WhatsApp")
        transition(prep["id"], "PREPARING", "Empacando el pedido")

        # Pedido pendiente reciente (recogida, efectivo)
        order("carlos.ramirez@example.com", [(7, 1), (10, 3)], fulfillment="PICKUP", payment="CASH")

        # Pedidos pagados y entregados; después se reparten en la última semana para el gráfico
        sales_plan = [
            ("maria.lopez@example.com", [(3, 1), (6, 2)], "TRANSFER", "DELIVERY"),
            ("laura.gomez@example.com", [(2, 1), (9, 1)], "CASH", "DELIVERY"),
            ("carlos.ramirez@example.com", [(8, 2)], "CASH", "PICKUP"),
            ("maria.lopez@example.com", [(1, 1), (4, 1)], "TRANSFER", "PICKUP"),
            ("laura.gomez@example.com", [(6, 1), (10, 2)], "CASH", "DELIVERY"),
        ]
        for email, items, payment, fulfillment in sales_plan:
            created = order(email, items, fulfillment=fulfillment, payment=payment)
            transition(created["id"], "CONFIRMED")
            transition(created["id"], "PREPARING")
            transition(created["id"], "READY")
            if fulfillment == "DELIVERY":
                transition(created["id"], "OUT_FOR_DELIVERY", "Asignado al domiciliario")
            transition(created["id"], "DELIVERED", "Entregado al cliente")

        # Pedido cancelado
        cancelled = order("carlos.ramirez@example.com", [(4, 1)], payment="TRANSFER")
        transition(cancelled["id"], "CONFIRMED")
        transition(cancelled["id"], "CANCELLED", "Cliente solicitó cancelación")

        # Otro pedido pendiente de confirmación
        order(
            "maria.lopez@example.com",
            [(5, 1), (6, 1)],
            fulfillment="PICKUP",
            payment="TRANSFER",
            notes="Pasaré por la tarde.",
        )

        # Movimiento manual de inventario
        _post(
            client,
            "/admin/inventory/adjust",
            {"product_id": 1, "delta": 12, "note": "Compra a proveedor - factura 1042"},
            admin_token,
        )


def spread_historical_orders(settings: Settings, historical: list[tuple[str, int]]) -> None:
    now = datetime.now(UTC)
    with open_session(settings) as db:
        for code, days_ago in historical:
            row = db.query(Order).filter(Order.code == code).one_or_none()
            if row is None:
                continue
            moved = now - timedelta(days=days_ago, hours=2 + days_ago)
            row.created_at = moved
            row.confirmed_at = moved + timedelta(minutes=4)
            row.ready_at = moved + timedelta(minutes=18)
            row.delivered_at = moved + timedelta(minutes=42)
            row.updated_at = moved + timedelta(minutes=42)
        db.commit()


def _load_system_fonts() -> None:
    """El plugin offscreen de Qt en Windows no carga las fuentes del sistema automáticamente."""
    windows_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for filename in (
        "segoeui.ttf",
        "segoeuib.ttf",
        "seguisb.ttf",
        "segoeuisl.ttf",
        "consola.ttf",
        "seguiemj.ttf",
        "seguisym.ttf",
    ):
        font_path = windows_dir / filename
        if font_path.is_file():
            QFontDatabase.addApplicationFont(str(font_path))


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv[:1])
    _load_system_fonts()
    app.setStyleSheet(STYLESHEET)
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="petfood-demo-") as tmp:
        data_dir = Path(tmp) / "PetFood"
        port = find_available_port(8765, "127.0.0.1")
        settings = Settings(
            data_dir=data_dir,
            host="127.0.0.1",
            port=port,
            environment="test",
            seed_default_admin=False,
            seed_demo_data=False,
        )
        prepare_database(settings)
        create_first_admin(
            settings,
            name="Laura Gómez",
            email="admin@petfood.com",
            password="Admin1234!",
            store_name="PetFood La Casa",
        )
        server = ApiServer(settings)
        if not server.start():
            print("No se pudo iniciar el servidor:", server.last_error)
            return 1
        try:
            base = f"{server.local_base}/api/v1"
            seed_demo_data(base)
            # Distribuye los pedidos entregados en los últimos días para el gráfico semanal
            with open_session(settings) as db:
                delivered = (
                    db.query(Order)
                    .filter(Order.status == "DELIVERED")
                    .order_by(Order.id.asc())
                    .all()
                )
                # El pedido entregado más reciente queda con fecha de hoy; el resto se reparte
                # en los cuatro días anteriores para mostrar un gráfico semanal variado.
                historical = [
                    (row.code, (len(delivered) - 1) - index) for index, row in enumerate(delivered)
                ]
            spread_historical_orders(settings, historical)

            window = MainWindow(settings, server, auto_start=False)
            window.resize(1360, 880)
            window.show()
            if not window.login_with("admin@petfood.com", "Admin1234!"):
                print("No se pudo iniciar sesión en la demo")
                return 1
            app.processEvents()

            pages = [
                ("dashboard", "01-tablero"),
                ("server", "02-servidor"),
                ("orders", "03-pedidos"),
                ("products", "04-productos"),
                ("inventory", "05-inventario"),
                ("categories", "06-categorias"),
                ("customers", "07-clientes"),
                ("users", "08-usuarios"),
                ("reports", "09-reportes"),
                ("settings", "10-configuracion"),
                ("audit", "11-auditoria"),
            ]
            for key, filename in pages:
                window._navigate(key)
                app.processEvents()
                pixmap = window.grab()
                target = OUTPUT_DIR / f"{filename}.png"
                pixmap.save(str(target), "PNG")
                print("Captura guardada:", target.relative_to(ROOT))
            window.close()
        finally:
            server.stop()
            close_logging()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
