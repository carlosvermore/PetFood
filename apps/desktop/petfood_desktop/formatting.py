"""Utilidades puras de formato y reglas de presentación compartidas por la interfaz."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

ORDER_STATUS_LABELS: dict[str, str] = {
    "PENDING": "Pendiente",
    "CONFIRMED": "Confirmado",
    "PREPARING": "En preparación",
    "READY": "Listo",
    "OUT_FOR_DELIVERY": "En camino",
    "DELIVERED": "Entregado",
    "CANCELLED": "Cancelado",
}

ORDER_STATUS_TONES: dict[str, str] = {
    "PENDING": "warning",
    "CONFIRMED": "info",
    "PREPARING": "violet",
    "READY": "brand",
    "OUT_FOR_DELIVERY": "indigo",
    "DELIVERED": "success",
    "CANCELLED": "danger",
}

PAYMENT_STATUS_LABELS: dict[str, str] = {
    "PENDING": "Pago pendiente",
    "PAID": "Pagado",
    "REFUNDED": "Reembolsado",
}

PAYMENT_STATUS_TONES: dict[str, str] = {
    "PENDING": "warning",
    "PAID": "success",
    "REFUNDED": "neutral",
}

PAYMENT_METHOD_LABELS: dict[str, str] = {"CASH": "Efectivo", "TRANSFER": "Transferencia"}

FULFILLMENT_LABELS: dict[str, str] = {
    "DELIVERY": "Entrega a domicilio",
    "PICKUP": "Recoger en tienda",
}

FULFILLMENT_SHORT: dict[str, str] = {"DELIVERY": "Domicilio", "PICKUP": "Recogida"}

ROLE_LABELS: dict[str, str] = {
    "ADMIN": "Administrador",
    "STAFF": "Empleado",
    "CUSTOMER": "Cliente",
}

INVENTORY_REASON_LABELS: dict[str, str] = {
    "SEED": "Inventario inicial",
    "ORDER_CREATED": "Pedido creado",
    "ORDER_CANCELLED": "Pedido cancelado",
    "ADJUSTMENT": "Ajuste manual",
}

AUDIT_ACTION_LABELS: dict[str, str] = {
    "order.created": "Pedido creado",
    "order.status_changed": "Cambio de estado",
    "order.cancelled_by_customer": "Pedido cancelado por cliente",
    "order.payment_marked_paid": "Pago registrado",
    "product.created": "Producto creado",
    "product.updated": "Producto actualizado",
    "product.image_uploaded": "Imagen actualizada",
    "product.deleted": "Producto eliminado",
    "product.deactivated": "Producto desactivado",
    "category.created": "Categoría creada",
    "category.updated": "Categoría actualizada",
    "category.deleted": "Categoría eliminada",
    "inventory.adjusted": "Ajuste de inventario",
    "settings.updated": "Configuración actualizada",
    "user.created": "Usuario creado",
    "user.updated": "Usuario actualizado",
    "auth.login": "Inicio de sesión",
    "auth.registered": "Registro de usuario",
    "auth.profile_updated": "Perfil actualizado",
    "auth.password_changed": "Contraseña cambiada",
    "address.created": "Dirección creada",
    "address.updated": "Dirección actualizada",
    "address.deleted": "Dirección eliminada",
    "demo.seeded": "Datos demo cargados",
}

AUDIT_ENTITY_LABELS: dict[str, str] = {
    "order": "Pedido",
    "product": "Producto",
    "category": "Categoría",
    "user": "Usuario",
    "address": "Dirección",
    "store_config": "Configuración",
    "system": "Sistema",
}

AUDIT_FIELD_LABELS: dict[str, str] = {
    "name": "nombre",
    "slug": "slug",
    "description": "descripción",
    "icon": "icono",
    "sort_order": "orden",
    "is_active": "activo",
    "category_id": "categoría",
    "price_cents": "precio",
    "compare_at_price_cents": "precio anterior",
    "low_stock_threshold": "umbral de stock bajo",
    "image_url": "imagen",
    "is_featured": "destacado",
    "email": "correo",
    "phone": "teléfono",
    "role": "rol",
    "password": "contraseña",
    "store_name": "nombre de la tienda",
    "tagline": "eslogan",
    "address": "dirección",
    "currency": "moneda",
    "currency_symbol": "símbolo de moneda",
    "currency_decimals": "decimales de moneda",
    "locale": "idioma",
    "delivery_fee_cents": "costo de envío",
    "pickup_enabled": "recoger en tienda",
    "delivery_enabled": "entrega a domicilio",
    "fields": "campos",
    "code": "código",
    "total_cents": "total",
    "from": "desde",
    "to": "hasta",
    "note": "nota",
    "delta": "ajuste",
    "stock_after": "stock final",
    "reason": "motivo",
    "demo": "demo",
    "customers": "clientes",
    "staff": "empleados",
    "orders": "pedidos",
}

AUDIT_REASON_LABELS: dict[str, str] = {
    "referenced_by_orders": "Referenciado por pedidos",
}

NEXT_ACTION_LABELS: dict[str, str] = {
    "PENDING": "Volver a pendiente",
    "CONFIRMED": "Confirmar pedido",
    "PREPARING": "Iniciar preparación",
    "READY": "Marcar como listo",
    "OUT_FOR_DELIVERY": "Enviar a domicilio",
    "DELIVERED": "Marcar como entregado",
    "CANCELLED": "Cancelar pedido",
}


def _group_thousands(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def format_money(cents: int | None, *, decimals: int = 0, symbol: str = "$") -> str:
    """Formato de moneda es-CO: $ 45.900 (COP) o $ 12,50 (dos decimales)."""
    if cents is None:
        return "—"
    negative = cents < 0
    absolute = abs(int(cents))
    scale = 10**decimals
    whole, fraction = divmod(absolute, scale)
    text = _group_thousands(whole)
    if decimals > 0:
        text += "," + str(fraction).rjust(decimals, "0")
    prefix = f"{symbol} " if symbol else ""
    return f"{'-' if negative else ''}{prefix}{text}"


def parse_money_to_cents(raw: str, decimals: int = 0) -> int | None:
    """Convierte texto escrito por el usuario a unidades menores; None si es inválido."""
    text = (raw or "").strip().replace(" ", "")
    if not text:
        return None
    if decimals == 0:
        normalized = text.replace(".", "").replace(",", "")
    else:
        last_comma = text.rfind(",")
        last_dot = text.rfind(".")
        if last_comma != -1 and last_dot != -1:
            if last_comma > last_dot:
                normalized = text.replace(".", "").replace(",", ".")
            else:
                normalized = text.replace(",", "")
        elif last_comma != -1:
            normalized = text.replace(",", ".")
        else:
            normalized = text
    if any(ch not in "0123456789." for ch in normalized) or normalized.count(".") > 1:
        return None
    if normalized.startswith(".") or normalized.endswith("."):
        return None
    try:
        value = float(normalized)
    except ValueError:
        return None
    if value < 0:
        return None
    return int(round(value * (10**decimals)))


def cents_to_input(cents: int | None, decimals: int = 0) -> str:
    if cents is None:
        return ""
    scale = 10**decimals
    whole, fraction = divmod(int(cents), scale)
    if decimals > 0:
        return f"{whole}.{str(fraction).rjust(decimals, '0')}"
    return str(whole)


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone()
    return parsed


def format_datetime(value: str | None, *, with_time: bool = True) -> str:
    parsed = _parse_datetime(value)
    if parsed is None:
        return "—"
    if with_time:
        return parsed.strftime("%d/%m/%Y %H:%M")
    return parsed.strftime("%d/%m/%Y")


class CurrencyFormatter:
    """Moneda activa de la tienda, cargada desde /settings/public."""

    def __init__(self) -> None:
        self.currency: str = "COP"
        self.symbol: str = "$"
        self.decimals: int = 0
        self.locale: str = "es-CO"

    def load(self, api: object) -> None:
        try:
            data = api.get("/settings/public")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - se conserva la moneda por defecto
            return
        if isinstance(data, dict):
            self.currency = str(data.get("currency") or "COP")
            self.symbol = str(data.get("currency_symbol") or "$")
            try:
                self.decimals = int(data.get("currency_decimals") or 0)
            except (TypeError, ValueError):
                self.decimals = 0
            self.locale = str(data.get("locale") or "es-CO")

    def format(self, cents: int | None) -> str:
        return format_money(cents, decimals=self.decimals, symbol=self.symbol)

    def parse(self, raw: str) -> int | None:
        return parse_money_to_cents(raw, self.decimals)

    def to_input(self, cents: int | None) -> str:
        return cents_to_input(cents, self.decimals)


def audit_action_label(action: str) -> str:
    return AUDIT_ACTION_LABELS.get(action, action)


def audit_entity_label(entity: str) -> str:
    return AUDIT_ENTITY_LABELS.get(entity, entity)


def _audit_text(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _audit_int(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def _audit_join(*parts: str | None) -> str | None:
    present = [part for part in parts if part]
    return " · ".join(present) if present else None


def _audit_value_text(value: Any) -> str:
    if isinstance(value, bool):
        return "Sí" if value else "No"
    if value is None:
        return "—"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _audit_fields_text(value: Any) -> str | None:
    if not isinstance(value, list):
        return None
    labels = [AUDIT_FIELD_LABELS.get(str(field), str(field)) for field in value]
    return ", ".join(labels) if labels else None


def _audit_count(value: Any, singular: str, plural: str) -> str | None:
    count = _audit_int(value)
    if count is None:
        return None
    return f"{count} {singular if count == 1 else plural}"


def _audit_generic_detail(detail: dict[str, Any], currency: CurrencyFormatter) -> str:
    parts: list[str] = []
    for key, value in detail.items():
        label = AUDIT_FIELD_LABELS.get(str(key), str(key))
        cents = _audit_int(value)
        if str(key).endswith("_cents") and cents is not None:
            parts.append(f"{label}: {currency.format(cents)}")
        else:
            parts.append(f"{label}: {_audit_value_text(value)}")
    return " · ".join(parts)


def format_audit_detail(
    action: str,
    detail: dict[str, Any] | None,
    currency: CurrencyFormatter,
) -> str:
    """Resumen legible para la columna Detalle; el JSON original queda en el tooltip."""
    data = detail or {}
    if not data:
        return "—"
    code = _audit_text(data.get("code"))
    note = _audit_text(data.get("note"))

    def money(key: str) -> str | None:
        cents = _audit_int(data.get(key))
        return currency.format(cents) if cents is not None else None

    formatted: str | None = None
    if action == "order.created":
        total = money("total_cents")
        formatted = _audit_join(
            f"Pedido {code}" if code else None,
            f"Total {total}" if total else None,
        )
    elif action == "order.status_changed":
        origin = _audit_text(data.get("from"))
        target = _audit_text(data.get("to"))
        if origin and target:
            origin_label = ORDER_STATUS_LABELS.get(origin, origin)
            target_label = ORDER_STATUS_LABELS.get(target, target)
            formatted = _audit_join(
                f"Pedido {code}" if code else None,
                f"{origin_label} → {target_label}",
            )
    elif action == "order.cancelled_by_customer":
        formatted = f"Pedido {code}" if code else None
    elif action == "order.payment_marked_paid":
        formatted = _audit_join(
            f"Pedido {code}" if code else None,
            f"Nota: {note}" if note else None,
        )
    elif action == "product.created":
        name = _audit_text(data.get("name"))
        price = money("price_cents")
        stock = _audit_int(data.get("stock"))
        formatted = _audit_join(
            name,
            f"Precio {price}" if price else None,
            f"Stock: {stock}" if stock is not None else None,
        )
    elif action in (
        "product.updated",
        "category.updated",
        "user.updated",
        "settings.updated",
    ):
        fields = _audit_fields_text(data.get("fields"))
        formatted = f"Campos: {fields}" if fields else None
    elif action == "product.deactivated":
        reason = _audit_text(data.get("reason"))
        if reason:
            formatted = f"Motivo: {AUDIT_REASON_LABELS.get(reason, reason)}"
    elif action == "category.created":
        slug = _audit_text(data.get("slug"))
        formatted = _audit_join(
            _audit_text(data.get("name")),
            f"slug: {slug}" if slug else None,
        )
    elif action == "category.deleted":
        formatted = _audit_text(data.get("name"))
    elif action == "inventory.adjusted":
        delta = _audit_int(data.get("delta"))
        stock_after = _audit_int(data.get("stock_after"))
        signed = f"{delta:+d}" if delta is not None else None
        formatted = _audit_join(
            f"{signed} unidades" if signed else None,
            f"Stock final: {stock_after}" if stock_after is not None else None,
            f"Nota: {note}" if note else None,
        )
    elif action == "user.created":
        role = _audit_text(data.get("role"))
        role_label = f"Rol: {ROLE_LABELS.get(role, role)}" if role else None
        formatted = _audit_join(_audit_text(data.get("email")), role_label)
    elif action == "auth.registered":
        formatted = _audit_join(
            _audit_text(data.get("email")),
            "Cuenta demo" if data.get("demo") is True else None,
        )
    elif action == "demo.seeded":
        formatted = _audit_join(
            _audit_count(data.get("customers"), "cliente", "clientes"),
            _audit_count(data.get("staff"), "empleado", "empleados"),
            _audit_count(data.get("orders"), "pedido", "pedidos"),
        )
    return formatted or _audit_generic_detail(data, currency)


def admin_next_statuses(status: str, fulfillment_type: str) -> list[str]:
    """Transiciones permitidas para el personal (espejo de la máquina de estados)."""
    mapping: dict[str, list[str]] = {
        "PENDING": ["CONFIRMED", "CANCELLED"],
        "CONFIRMED": ["PREPARING", "CANCELLED"],
        "PREPARING": ["READY", "CANCELLED"],
        "READY": (
            ["OUT_FOR_DELIVERY", "CANCELLED"]
            if fulfillment_type == "DELIVERY"
            else ["DELIVERED", "CANCELLED"]
        ),
        "OUT_FOR_DELIVERY": ["DELIVERED"],
    }
    return list(mapping.get(status, []))
