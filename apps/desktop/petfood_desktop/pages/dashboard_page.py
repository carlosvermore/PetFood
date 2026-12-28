"""Página «Tablero»: indicadores de ventas, pedidos y productos."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QWidget

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from ..formatting import (
    ORDER_STATUS_LABELS,
    ORDER_STATUS_TONES,
    PAYMENT_STATUS_LABELS,
    PAYMENT_STATUS_TONES,
    CurrencyFormatter,
    format_datetime,
)
from .base import BasePage

WEEKDAYS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


def day_label(iso_date: str) -> str:
    try:
        parsed = datetime.strptime(iso_date, "%Y-%m-%d")
    except ValueError:
        return iso_date
    return f"{WEEKDAYS[parsed.weekday()]} {parsed.day}"


class DashboardPage(BasePage):
    def __init__(
        self, api: DesktopApi, currency: CurrencyFormatter, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.currency = currency
        self.data: dict[str, Any] | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Tablero",
            "Resumen en tiempo real de tu tienda: ventas, pedidos, inventario y clientes.",
        )
        self.refresh_button = widgets.button("Actualizar", "primary", on_click=self.refresh)
        header.add_action(self.refresh_button)
        self.body.addWidget(header)

        self.banner = widgets.Banner()
        self.body.addWidget(self.banner)

        kpi_grid = QGridLayout()
        kpi_grid.setHorizontalSpacing(14)
        kpi_grid.setVerticalSpacing(14)
        self.kpis: dict[str, widgets.KpiCard] = {
            "revenue_today": widgets.KpiCard("Ventas de hoy"),
            "revenue_30d": widgets.KpiCard("Ventas últimos 30 días"),
            "orders_open": widgets.KpiCard("Pedidos abiertos"),
            "customers": widgets.KpiCard("Clientes registrados"),
        }
        for index, card in enumerate(self.kpis.values()):
            kpi_grid.addWidget(card, index // 4, index % 4)
            kpi_grid.setColumnStretch(index % 4, 1)
        self.body.addLayout(kpi_grid)

        middle = QHBoxLayout()
        middle.setSpacing(16)

        chart_card = widgets.Card(
            "Ventas de los últimos 7 días", "Ingresos de pedidos pagados por día (UTC)."
        )
        self.chart = widgets.BarChart()
        chart_card.body.addWidget(self.chart)
        middle.addWidget(chart_card, 3)

        status_card = widgets.Card(
            "Pedidos por estado", "Distribución actual de todos los pedidos."
        )
        self.status_table = widgets.DataTable(["Estado", "Pedidos"], stretch_column=0)
        self.status_table.setMinimumHeight(220)
        status_card.body.addWidget(self.status_table)
        middle.addWidget(status_card, 2)
        self.body.addLayout(middle)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)

        top_card = widgets.Card("Productos más vendidos", "Sin incluir pedidos cancelados.")
        self.top_table = widgets.DataTable(
            ["#", "Producto", "Unidades", "Ingresos"], stretch_column=1
        )
        self.top_table.setMinimumHeight(220)
        top_card.body.addWidget(self.top_table)
        bottom.addWidget(top_card, 1)

        recent_card = widgets.Card("Pedidos recientes", "Últimos 5 pedidos registrados.")
        self.recent_table = widgets.DataTable(
            ["Código", "Cliente", "Total", "Estado", "Pago"], stretch_column=1
        )
        self.recent_table.setMinimumHeight(220)
        recent_card.body.addWidget(self.recent_table)
        bottom.addWidget(recent_card, 1)
        self.body.addLayout(bottom)
        self.body.addStretch(1)

    def refresh(self) -> None:
        self.banner.clear()
        try:
            data = self.api.get("/admin/dashboard")
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.data = data
        self._apply(data)

    def _apply(self, data: dict[str, Any]) -> None:
        orders_today = data.get("orders_today", 0)
        orders_total = data.get("orders_total", 0)
        self.kpis["revenue_today"].set_value(
            self.currency.format(data.get("revenue_today_cents", 0)),
            f"{orders_today} {'pedido' if orders_today == 1 else 'pedidos'} hoy",
        )
        self.kpis["revenue_30d"].set_value(
            self.currency.format(data.get("revenue_30d_cents", 0)),
            f"{orders_total} pedidos históricos",
        )
        self.kpis["orders_open"].set_value(
            str(data.get("orders_open", 0)), "Pendientes de entrega o cancelación"
        )
        self.kpis["customers"].set_value(
            str(data.get("customers_count", 0)),
            f"{data.get('active_products', 0)} productos activos",
        )

        low_stock = int(data.get("low_stock_count", 0) or 0)
        if low_stock > 0:
            self.banner.show_message(
                f"Hay {low_stock} {'producto' if low_stock == 1 else 'productos'} con stock bajo. "
                "Revisa la sección Inventario para reponerlos.",
                "warning",
            )

        today = datetime.now(UTC).date().isoformat()
        chart_items: list[tuple[str, float, str, bool]] = []
        for day in data.get("sales_last_7_days", []):
            date_text = str(day.get("date", ""))
            revenue = float(day.get("revenue_cents", 0) or 0)
            top_text = self.currency.format(int(revenue)) if revenue > 0 else "—"
            chart_items.append((day_label(date_text), revenue, top_text, date_text == today))
        self.chart.set_items(chart_items)

        status_rows = []
        for item in data.get("orders_by_status", []):
            status = str(item.get("status", ""))
            status_rows.append(
                [
                    widgets.BadgeSpec(
                        ORDER_STATUS_LABELS.get(status, status),
                        ORDER_STATUS_TONES.get(status, "neutral"),
                    ),
                    str(item.get("count", 0)),
                ]
            )
        self.status_table.set_rows(status_rows)

        top_rows = []
        for index, item in enumerate(data.get("top_products", []), start=1):
            top_rows.append(
                [
                    str(index),
                    str(item.get("name", "")),
                    str(item.get("units_sold", 0)),
                    self.currency.format(item.get("revenue_cents", 0)),
                ]
            )
        self.top_table.set_rows(top_rows)

        recent_rows = []
        for order in data.get("recent_orders", []):
            status = str(order.get("status", ""))
            payment = str(order.get("payment_status", ""))
            recent_rows.append(
                [
                    str(order.get("code", "")),
                    str(order.get("customer_name", "")),
                    self.currency.format(order.get("total_cents", 0)),
                    widgets.BadgeSpec(
                        ORDER_STATUS_LABELS.get(status, status),
                        ORDER_STATUS_TONES.get(status, "neutral"),
                    ),
                    widgets.BadgeSpec(
                        PAYMENT_STATUS_LABELS.get(payment, payment),
                        PAYMENT_STATUS_TONES.get(payment, "neutral"),
                    ),
                ]
            )
        self.recent_table.set_rows(recent_rows)
        self._latest_created = format_datetime(datetime.now(UTC).isoformat())
