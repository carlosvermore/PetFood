"""Página «Configuración» (solo administradores): datos de la tienda, moneda y entrega."""

from __future__ import annotations

import re
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from ..formatting import CurrencyFormatter, format_money, parse_money_to_cents
from .base import BasePage

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CURRENCY_PATTERN = re.compile(r"^[A-Za-z]{3}$")

FIELD_MAPPING = {
    "store_name": "store_name",
    "tagline": "tagline",
    "phone": "phone",
    "email": "email",
    "address": "address",
    "currency": "currency",
    "currency_symbol": "currency_symbol",
    "currency_decimals": "currency_decimals",
    "locale": "locale",
    "delivery_fee_cents": "delivery_fee",
}


class SettingsPage(BasePage):
    settings_saved = Signal()

    def __init__(
        self, api: DesktopApi, currency: CurrencyFormatter, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.currency = currency
        self.loaded: dict[str, Any] = {}
        self.fields: dict[str, widgets.Field] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Configuración de la tienda",
            "Datos de contacto, moneda, costo de envío y canales de entrega. Los cambios se "
            "reflejan de inmediato en la tienda web y la app Android.",
        )
        self.save_button = widgets.button("Guardar cambios", "primary", on_click=self._save)
        header.add_action(self.save_button)
        self.body.addWidget(header)

        self.banner = widgets.Banner()
        self.body.addWidget(self.banner)

        # --- Identidad ----------------------------------------------------
        identity = widgets.Card("Identidad", "Cómo se presenta tu tienda ante los clientes.")
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)
        self.store_name_input = QLineEdit()
        self.store_name_input.setMaxLength(120)
        self._add_field(grid, "store_name", "Nombre de la tienda", self.store_name_input, 0, 0)
        self.tagline_input = QLineEdit()
        self.tagline_input.setMaxLength(200)
        self._add_field(grid, "tagline", "Eslogan", self.tagline_input, 0, 1)
        self.phone_input = QLineEdit()
        self.phone_input.setMaxLength(40)
        self._add_field(grid, "phone", "Teléfono / WhatsApp", self.phone_input, 1, 0)
        self.email_input = QLineEdit()
        self._add_field(grid, "email", "Correo de contacto", self.email_input, 1, 1)
        self.address_input = QLineEdit()
        self.address_input.setMaxLength(255)
        self._add_field(grid, "address", "Dirección de la tienda", self.address_input, 2, 0, span=2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        identity.body.addLayout(grid)
        self.body.addWidget(identity)

        # --- Entrega y moneda --------------------------------------------
        delivery = widgets.Card(
            "Entrega y moneda",
            "Controla los costos y los canales disponibles al finalizar la compra.",
        )
        grid2 = QGridLayout()
        grid2.setHorizontalSpacing(14)
        grid2.setVerticalSpacing(10)
        self.currency_input = QLineEdit()
        self.currency_input.setMaxLength(3)
        self._add_field(
            grid2,
            "currency",
            "Moneda (ISO 4217)",
            self.currency_input,
            0,
            0,
            "Código de 3 letras, por ejemplo COP o USD.",
        )
        self.symbol_input = QLineEdit()
        self.symbol_input.setMaxLength(4)
        self._add_field(grid2, "currency_symbol", "Símbolo", self.symbol_input, 0, 1)

        self.decimals_combo = QComboBox()
        self.decimals_combo.addItem("0 · pesos sin centavos (COP)", 0)
        self.decimals_combo.addItem("2 · centavos (USD, EUR)", 2)
        self.decimals_combo.currentIndexChanged.connect(self._update_fee_preview)
        self._add_field(grid2, "currency_decimals", "Decimales", self.decimals_combo, 1, 0)
        self.locale_input = QLineEdit()
        self.locale_input.setMaxLength(16)
        self.locale_input.setPlaceholderText("es-CO")
        self._add_field(grid2, "locale", "Configuración regional", self.locale_input, 1, 1)

        self.delivery_fee_input = QLineEdit()
        self.delivery_fee_input.setPlaceholderText("5000")
        self.delivery_fee_input.textChanged.connect(self._update_fee_preview)
        self._add_field(
            grid2,
            "delivery_fee",
            "Costo de envío a domicilio",
            self.delivery_fee_input,
            2,
            0,
            "Se suma al total solo cuando el cliente elige entrega a domicilio.",
        )
        self.fee_preview = QLabel("")
        self.fee_preview.setProperty("role", "muted")
        self.fee_preview.setWordWrap(True)
        preview_box = QWidget()
        preview_layout = QVBoxLayout(preview_box)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        preview_layout.setSpacing(4)
        preview_caption = QLabel("VISTA PREVIA")
        preview_caption.setProperty("role", "fieldLabel")
        preview_layout.addWidget(preview_caption)
        preview_layout.addWidget(self.fee_preview)
        preview_layout.addStretch(1)
        grid2.addWidget(preview_box, 2, 1)
        grid2.setColumnStretch(0, 1)
        grid2.setColumnStretch(1, 1)
        delivery.body.addLayout(grid2)

        channels_row = QHBoxLayout()
        channels_row.setSpacing(14)
        self.delivery_check = QCheckBox("Entrega a domicilio")
        self.pickup_check = QCheckBox("Recogida en tienda")
        channels_row.addWidget(self.delivery_check)
        channels_row.addWidget(self.pickup_check)
        channels_row.addStretch(1)
        delivery.body.addLayout(channels_row)

        notes = QLabel(
            "Los importes se almacenan en unidades menores (sin decimales para COP). Cambiar la "
            "moneda no convierte los precios existentes: ajústalos si es necesario. Debe quedar "
            "habilitado al menos un método de entrega. Los pedidos ya creados conservan el costo "
            "de envío con el que fueron registrados."
        )
        notes.setProperty("role", "muted")
        notes.setWordWrap(True)
        delivery.body.addWidget(notes)
        self.body.addWidget(delivery)

        footer = QHBoxLayout()
        footer.addStretch(1)
        footer.addWidget(widgets.button("Guardar configuración", "primary", on_click=self._save))
        self.body.addLayout(footer)
        self.body.addStretch(1)

    def _add_field(
        self,
        grid: QGridLayout,
        key: str,
        label: str,
        control: QWidget,
        row: int,
        column: int,
        hint: str | None = None,
        span: int = 1,
    ) -> None:
        field = widgets.Field(label, control, hint)
        self.fields[key] = field
        grid.addWidget(field, row, column, 1, span)

    # ------------------------------------------------------------- datos
    def _populate(self, data: dict[str, Any]) -> None:
        self.loaded = dict(data)
        self.store_name_input.setText(str(data.get("store_name", "")))
        self.tagline_input.setText(str(data.get("tagline", "")))
        self.phone_input.setText(str(data.get("phone", "")))
        self.email_input.setText(str(data.get("email", "")))
        self.address_input.setText(str(data.get("address", "")))
        self.currency_input.setText(str(data.get("currency", "COP")))
        self.symbol_input.setText(str(data.get("currency_symbol", "$")))
        decimals = int(data.get("currency_decimals", 0) or 0)
        index = self.decimals_combo.findData(decimals)
        self.decimals_combo.setCurrentIndex(index if index >= 0 else 0)
        self.locale_input.setText(str(data.get("locale", "es-CO")))
        self.delivery_fee_input.setText(
            _cents_to_input(int(data.get("delivery_fee_cents", 0) or 0), decimals)
        )
        self.delivery_check.setChecked(bool(data.get("delivery_enabled", True)))
        self.pickup_check.setChecked(bool(data.get("pickup_enabled", True)))
        self._update_fee_preview()

    def refresh(self) -> None:
        self.banner.clear()
        self._clear_field_errors()
        try:
            data = self.api.get("/admin/settings")
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self._populate(data)

    def _clear_field_errors(self) -> None:
        for field in self.fields.values():
            field.set_error(None)

    def _decimals(self) -> int:
        return int(self.decimals_combo.currentData() or 0)

    def _update_fee_preview(self, *_: Any) -> None:
        parsed = parse_money_to_cents(self.delivery_fee_input.text(), self._decimals())
        if parsed is None:
            self.fee_preview.setText("Ingresa un valor válido (puede ser 0).")
            return
        symbol = self.symbol_input.text().strip() or "$"
        preview = format_money(parsed, decimals=self._decimals(), symbol=symbol)
        self.fee_preview.setText(f"Se mostrará como {preview} en la tienda.")

    def _save(self) -> None:
        self.banner.clear()
        self._clear_field_errors()
        decimals = self._decimals()
        fee_cents = parse_money_to_cents(self.delivery_fee_input.text(), decimals)
        values = {
            "store_name": self.store_name_input.text().strip(),
            "tagline": self.tagline_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "email": self.email_input.text().strip().lower(),
            "address": self.address_input.text().strip(),
            "currency": self.currency_input.text().strip().upper(),
            "currency_symbol": self.symbol_input.text().strip(),
            "currency_decimals": decimals,
            "locale": self.locale_input.text().strip() or "es-CO",
            "delivery_fee_cents": fee_cents,
            "pickup_enabled": self.pickup_check.isChecked(),
            "delivery_enabled": self.delivery_check.isChecked(),
        }
        errors: dict[str, str] = {}
        if len(values["store_name"]) < 2:
            errors["store_name"] = "El nombre de la tienda es obligatorio."
        if not EMAIL_PATTERN.match(values["email"]):
            errors["email"] = "Ingresa un correo electrónico válido."
        if not CURRENCY_PATTERN.match(self.currency_input.text().strip()):
            errors["currency"] = "Usa un código ISO de 3 letras, por ejemplo COP o USD."
        if not values["currency_symbol"]:
            errors["currency_symbol"] = "Ingresa el símbolo de la moneda (por ejemplo $)."
        if fee_cents is None:
            errors["delivery_fee"] = "Ingresa un valor de envío válido (puede ser 0)."
        if not values["pickup_enabled"] and not values["delivery_enabled"]:
            errors["channels"] = "Debe estar habilitado al menos un método de entrega."
        if errors:
            for key, message in errors.items():
                if key in self.fields:
                    self.fields[key].set_error(message)
            self.banner.show_message(
                errors.get("channels") or "Revisa los campos marcados para continuar.", "error"
            )
            return

        payload = {**values, "delivery_fee_cents": int(fee_cents or 0)}
        self.save_button.setEnabled(False)
        try:
            saved = self.api.put("/admin/settings", payload)
        except ApiClientError as exc:
            self.save_button.setEnabled(True)
            if self.check_auth_error(exc):
                return
            for api_key, field_key in FIELD_MAPPING.items():
                if api_key in exc.field_errors and field_key in self.fields:
                    self.fields[field_key].set_error(exc.field_errors[api_key])
            self.banner.show_message(exc.message, "error")
            return
        self.save_button.setEnabled(True)
        self._populate(saved)
        self.banner.show_message(
            "Configuración guardada. Los cambios ya están disponibles en la tienda.", "success"
        )
        self.settings_saved.emit()


def _cents_to_input(cents: int, decimals: int) -> str:
    scale = 10**decimals
    whole, fraction = divmod(int(cents), scale)
    if decimals > 0:
        return f"{whole}.{str(fraction).rjust(decimals, '0')}"
    return str(whole)
