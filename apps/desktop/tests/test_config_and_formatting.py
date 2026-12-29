"""Pruebas de configuración, red local, QR, formato y reglas de estado."""

from __future__ import annotations

import json
import os
import socket
import sys
from pathlib import Path

from petfood_desktop import config
from petfood_desktop.app import ensure_standard_streams
from petfood_desktop.formatting import (
    CurrencyFormatter,
    admin_next_statuses,
    audit_action_label,
    audit_entity_label,
    cents_to_input,
    format_audit_detail,
    format_datetime,
    format_money,
    parse_money_to_cents,
)


def test_preferences_roundtrip_and_invalid_values(tmp_path: Path):
    prefs = config.DesktopPreferences(host="127.0.0.1", port=8123, auto_start_server=False)
    config.save_preferences(tmp_path, prefs)
    loaded = config.load_preferences(tmp_path)
    assert loaded == prefs

    assert config.load_preferences(tmp_path / "no-existe") == config.DesktopPreferences()

    broken = tmp_path / "desktop.json"
    broken.write_text("{no es json", encoding="utf-8")
    assert config.load_preferences(tmp_path) == config.DesktopPreferences()

    broken.write_text(json.dumps({"port": "abc", "host": 123}), encoding="utf-8")
    fallback = config.load_preferences(tmp_path)
    assert fallback.port == config.DEFAULT_PORT
    assert fallback.host == "0.0.0.0"

    broken.write_text(json.dumps({"port": 70000}), encoding="utf-8")
    assert config.load_preferences(tmp_path).port == config.DEFAULT_PORT

    # Los datos de demostracion se incluyen por defecto y pueden desactivarse
    assert config.DesktopPreferences().seed_demo_data is True
    assert config.load_preferences(tmp_path).seed_demo_data is True
    broken.write_text(json.dumps({"seed_demo_data": False}), encoding="utf-8")
    loaded_disabled = config.load_preferences(tmp_path)
    assert loaded_disabled.seed_demo_data is False
    assert loaded_disabled.port == config.DEFAULT_PORT


def test_ensure_standard_streams_replaces_missing_streams(monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(sys, "stdout", None)
        patch.setattr(sys, "stderr", None)
        ensure_standard_streams()
        assert sys.stdout is not None and sys.stderr is not None
        assert sys.stdout.name == os.devnull
        assert sys.stderr.name == os.devnull


def test_build_settings_disables_default_admin(desktop_data_dir: Path, free_port: int):
    prefs = config.DesktopPreferences(host="127.0.0.1", port=free_port)
    config.save_preferences(desktop_data_dir, prefs)
    settings = config.build_settings(desktop_data_dir)
    assert settings.seed_default_admin is False
    assert settings.seed_demo_data is True
    assert settings.host == "127.0.0.1"
    assert settings.port == free_port
    assert settings.data_dir == desktop_data_dir
    assert config.local_url(free_port) == f"http://127.0.0.1:{free_port}"

    config.save_preferences(
        desktop_data_dir,
        config.DesktopPreferences(host="127.0.0.1", port=free_port, seed_demo_data=False),
    )
    assert config.build_settings(desktop_data_dir).seed_demo_data is False


def test_port_helpers_detect_occupied_ports():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen(1)
        occupied = busy.getsockname()[1]
        assert config.is_port_free("127.0.0.1", occupied) is False
        chosen = config.find_available_port(occupied, host="127.0.0.1", attempts=5)
        assert chosen != occupied
        assert config.is_port_free("127.0.0.1", chosen) is True


def test_lan_url_helpers_and_ip_filtering():
    assert config.lan_urls(8000, ["192.168.1.20", "10.0.0.5"]) == [
        "http://192.168.1.20:8000",
        "http://10.0.0.5:8000",
    ]
    assert config.lan_urls(8000, []) == []
    # Las direcciones loopback/link-local nunca se ofrecen como URL LAN.
    assert config._usable_ip("127.0.0.1") is False
    assert config._usable_ip("169.254.10.2") is False
    assert config._usable_ip("192.168.0.15") is True
    assert config._usable_ip("texto") is False

    addresses = config.local_ip_addresses()
    assert isinstance(addresses, list)
    for ip in addresses:
        assert config._usable_ip(ip)

    assert config.host_exposes_lan("0.0.0.0") is True
    assert config.host_exposes_lan("::") is True
    assert config.host_exposes_lan("127.0.0.1") is False
    assert config.host_exposes_lan("192.168.1.61") is False


def test_qr_generation_returns_png():
    data = config.qr_png_bytes("http://192.168.1.30:8000")
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(data) > 200
    other = config.qr_png_bytes("http://192.168.1.31:8000")
    assert other != data


def test_format_money_cop_and_two_decimals():
    assert format_money(45900) == "$ 45.900"
    assert format_money(4590000, decimals=0) == "$ 4.590.000"
    assert format_money(1250, decimals=2) == "$ 12,50"
    assert format_money(5, decimals=2) == "$ 0,05"
    assert format_money(-45000) == "-$ 45.000"
    assert format_money(None) == "—"


def test_parse_money_and_cents_conversion():
    assert parse_money_to_cents("45.900") == 45900
    assert parse_money_to_cents(" 45900 ") == 45900
    assert parse_money_to_cents("12,50", 2) == 1250
    assert parse_money_to_cents("1.234,56", 2) == 123456
    assert parse_money_to_cents("1,234.56", 2) == 123456
    assert parse_money_to_cents("", 0) is None
    assert parse_money_to_cents("abc", 0) is None
    assert parse_money_to_cents("12.3.4", 2) is None
    assert cents_to_input(45900) == "45900"
    assert cents_to_input(1250, 2) == "12.50"
    assert cents_to_input(None) == ""


def test_datetime_formatting_is_tolerant():
    assert format_datetime(None) == "—"
    assert format_datetime("no-es-fecha") == "—"
    formatted = format_datetime("2026-03-15T15:30:00Z")
    assert len(formatted) == 16
    assert formatted[2] == "/" and formatted[5] == "/"
    assert len(format_datetime("2026-03-15T15:30:00Z", with_time=False)) == 10


def test_audit_labels_and_detail_formatting():
    currency = CurrencyFormatter()
    assert audit_action_label("order.created") == "Pedido creado"
    assert audit_action_label("auth.login") == "Inicio de sesión"
    assert audit_action_label("custom.action") == "custom.action"
    assert audit_entity_label("order") == "Pedido"
    assert audit_entity_label("store_config") == "Configuración"
    assert audit_entity_label("system") == "Sistema"
    assert audit_entity_label("custom") == "custom"

    assert format_audit_detail("auth.login", {}, currency) == "—"
    assert format_audit_detail("auth.login", None, currency) == "—"
    assert (
        format_audit_detail(
            "order.created", {"code": "PF-2026-000012", "total_cents": 42800}, currency
        )
        == "Pedido PF-2026-000012 · Total $ 42.800"
    )
    assert (
        format_audit_detail(
            "order.status_changed",
            {"code": "PF-2026-000010", "from": "CONFIRMED", "to": "CANCELLED"},
            currency,
        )
        == "Pedido PF-2026-000010 · Confirmado → Cancelado"
    )
    assert (
        format_audit_detail("order.cancelled_by_customer", {"code": "PF-2026-000011"}, currency)
        == "Pedido PF-2026-000011"
    )
    assert (
        format_audit_detail(
            "inventory.adjusted", {"delta": -2, "stock_after": 40, "note": "Merma"}, currency
        )
        == "-2 unidades · Stock final: 40 · Nota: Merma"
    )
    assert (
        format_audit_detail(
            "product.created",
            {"name": "Alimento premium", "price_cents": 89900, "stock": 24},
            currency,
        )
        == "Alimento premium · Precio $ 89.900 · Stock: 24"
    )
    assert (
        format_audit_detail("product.deactivated", {"reason": "referenced_by_orders"}, currency)
        == "Motivo: Referenciado por pedidos"
    )
    assert (
        format_audit_detail(
            "product.updated", {"fields": ["price_cents", "is_active"]}, currency
        )
        == "Campos: precio, activo"
    )
    assert (
        format_audit_detail(
            "user.created", {"email": "staff@petfood.com", "role": "STAFF"}, currency
        )
        == "staff@petfood.com · Rol: Empleado"
    )
    assert (
        format_audit_detail("demo.seeded", {"customers": 3, "staff": 1, "orders": 11}, currency)
        == "3 clientes · 1 empleado · 11 pedidos"
    )
    assert (
        format_audit_detail(
            "auth.registered", {"email": "ana@petfood.com", "demo": True}, currency
        )
        == "ana@petfood.com · Cuenta demo"
    )
    assert (
        format_audit_detail(
            "custom.action", {"total_cents": 42800, "note": "Hola", "is_active": False}, currency
        )
        == "total: $ 42.800 · nota: Hola · activo: No"
    )


def test_status_transition_rules():
    assert admin_next_statuses("PENDING", "DELIVERY") == ["CONFIRMED", "CANCELLED"]
    assert admin_next_statuses("READY", "DELIVERY") == ["OUT_FOR_DELIVERY", "CANCELLED"]
    assert admin_next_statuses("READY", "PICKUP") == ["DELIVERED", "CANCELLED"]
    assert admin_next_statuses("OUT_FOR_DELIVERY", "DELIVERY") == ["DELIVERED"]
    assert admin_next_statuses("DELIVERED", "DELIVERY") == []
    assert admin_next_statuses("CANCELLED", "PICKUP") == []
