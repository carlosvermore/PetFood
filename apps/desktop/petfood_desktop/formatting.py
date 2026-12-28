"""Utilidades puras de formato y reglas de presentación compartidas por la interfaz."""

from __future__ import annotations

from datetime import datetime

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
