"""Página «Clientes»: listado con búsqueda y estadísticas de compra."""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QWidget

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from ..formatting import CurrencyFormatter, format_datetime
from .base import BasePage


class CustomersPage(BasePage):
    def __init__(
        self, api: DesktopApi, currency: CurrencyFormatter, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.currency = currency
        self.customers: list[dict[str, Any]] = []
        self._query = ""
        self._build_ui()

    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Clientes",
            "Consulta los clientes registrados, su información de contacto y el valor de sus "
            "compras pagadas.",
        )
        self.refresh_button = widgets.button("Actualizar", "primary", on_click=self.refresh)
        header.add_action(self.refresh_button)
        self.body.addWidget(header)

        self.banner = widgets.Banner()
        self.body.addWidget(self.banner)

        filters = widgets.Card()
        filters.body.setContentsMargins(16, 12, 16, 12)
        filters.body.setSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre, correo o teléfono…")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.returnPressed.connect(self._apply_search)
        self.search_button = widgets.button("Buscar", "primary", on_click=self._apply_search)
        self.clear_button = widgets.button("Limpiar", "ghost", on_click=self._clear_search)
        row.addWidget(self.search_input, 1)
        row.addWidget(self.search_button)
        row.addWidget(self.clear_button)
        filters.body.addLayout(row)
        self.count_label = QLabel("")
        self.count_label.setProperty("role", "muted")
        filters.body.addWidget(self.count_label)
        self.body.addWidget(filters)

        table_card = widgets.Card()
        table_card.body.setContentsMargins(6, 6, 6, 6)
        self.table = widgets.DataTable(
            ["Cliente", "Correo", "Teléfono", "Pedidos", "Total pagado", "Registro", "Estado"],
            stretch_column=0,
        )
        self.table.setMinimumHeight(340)
        table_card.body.addWidget(self.table)
        self.body.addWidget(table_card)
        self.body.addStretch(1)

    def _apply_search(self) -> None:
        self._query = self.search_input.text().strip()
        self.refresh()

    def _clear_search(self) -> None:
        self.search_input.clear()
        self._query = ""
        self.refresh()

    def refresh(self) -> None:
        self.banner.clear()
        try:
            customers = self.api.get("/admin/customers", {"q": self._query or None})
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.customers = list(customers)
        rows: list[list[Any]] = []
        for customer in self.customers:
            rows.append(
                [
                    customer.get("name", ""),
                    customer.get("email", ""),
                    customer.get("phone") or "—",
                    str(customer.get("order_count", 0)),
                    self.currency.format(customer.get("total_spent_cents", 0)),
                    format_datetime(customer.get("created_at"), with_time=False),
                    widgets.BadgeSpec(
                        "Activo" if customer.get("is_active", True) else "Inactivo",
                        "success" if customer.get("is_active", True) else "neutral",
                    ),
                ]
            )
        self.table.set_rows(rows, data=self.customers)
        total = len(self.customers)
        self.count_label.setText(f"{total} {'cliente' if total == 1 else 'clientes'}")
