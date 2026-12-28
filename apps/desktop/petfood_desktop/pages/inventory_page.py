"""Página «Inventario»: existencias, ajustes manuales y trazabilidad de movimientos."""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QWidget,
)

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from ..formatting import INVENTORY_REASON_LABELS, format_datetime
from .base import BasePage


class InventoryPage(BasePage):
    def __init__(self, api: DesktopApi, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.api = api
        self.products: list[dict[str, Any]] = []
        self.movements: list[dict[str, Any]] = []
        self._products_by_id: dict[int, dict[str, Any]] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Inventario",
            "Consulta existencias por producto, registra entradas o salidas y revisa la "
            "trazabilidad de cada movimiento.",
        )
        self.refresh_button = widgets.button("Actualizar", "primary", on_click=self.refresh)
        header.add_action(self.refresh_button)
        self.body.addWidget(header)

        self.banner = widgets.Banner()
        self.body.addWidget(self.banner)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(14)
        self.kpi_total = widgets.KpiCard("Productos")
        self.kpi_units = widgets.KpiCard("Unidades en stock")
        self.kpi_low = widgets.KpiCard("Stock bajo")
        self.kpi_out = widgets.KpiCard("Agotados")
        for card in (self.kpi_total, self.kpi_units, self.kpi_low, self.kpi_out):
            kpi_row.addWidget(card, 1)
        self.body.addLayout(kpi_row)

        columns = QHBoxLayout()
        columns.setSpacing(16)

        adjust_card = widgets.Card(
            "Ajustar inventario",
            "Registra entradas por compras a proveedor o salidas por mermas y productos vencidos.",
        )
        self.adjust_banner = widgets.Banner()
        adjust_card.body.addWidget(self.adjust_banner)

        product_caption = QLabel("PRODUCTO")
        product_caption.setProperty("role", "fieldLabel")
        adjust_card.body.addWidget(product_caption)
        self.product_combo = QComboBox()
        self.product_combo.currentIndexChanged.connect(self._update_preview)
        adjust_card.body.addWidget(self.product_combo)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(0)
        self.mode_in = QPushButton("Entrada (+)")
        self.mode_in.setProperty("segment", "left")
        self.mode_in.setCheckable(True)
        self.mode_in.setChecked(True)
        self.mode_out = QPushButton("Salida (−)")
        self.mode_out.setProperty("segment", "right")
        self.mode_out.setCheckable(True)
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        self.mode_group.addButton(self.mode_in)
        self.mode_group.addButton(self.mode_out)
        self.mode_in.toggled.connect(self._update_preview)
        self.mode_out.toggled.connect(self._update_preview)
        mode_row.addWidget(self.mode_in)
        mode_row.addWidget(self.mode_out)
        adjust_card.body.addLayout(mode_row)

        quantity_caption = QLabel("CANTIDAD")
        quantity_caption.setProperty("role", "fieldLabel")
        adjust_card.body.addWidget(quantity_caption)
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setRange(1, 1_000_000)
        self.quantity_spin.setValue(1)
        self.quantity_spin.valueChanged.connect(self._update_preview)
        adjust_card.body.addWidget(self.quantity_spin)

        note_caption = QLabel("MOTIVO O NOTA")
        note_caption.setProperty("role", "fieldLabel")
        adjust_card.body.addWidget(note_caption)
        self.note_input = QLineEdit()
        self.note_input.setPlaceholderText("Compra a proveedor, producto vencido, merma…")
        self.note_input.setMaxLength(255)
        adjust_card.body.addWidget(self.note_input)

        self.preview_label = QLabel("Stock resultante: —")
        self.preview_label.setStyleSheet(
            "background: #f0fdfa; border: 1px solid #ccfbf1; border-radius: 10px; "
            "padding: 9px 12px; color: #115e59; font-weight: 700;"
        )
        adjust_card.body.addWidget(self.preview_label)

        self.adjust_button = widgets.button(
            "Aplicar ajuste", "primary", on_click=self._apply_adjust
        )
        adjust_card.body.addWidget(self.adjust_button)
        adjust_card.body.addStretch(1)
        columns.addWidget(adjust_card, 1)

        stock_card = widgets.Card("Existencias", "Selecciona una fila para cargarla en el ajuste.")
        self.stock_table = widgets.DataTable(
            ["Producto", "Categoría", "Stock", "Umbral", "Estado"], stretch_column=0
        )
        self.stock_table.setMinimumHeight(300)
        self.stock_table.itemSelectionChanged.connect(self._on_stock_selected)
        stock_card.body.addWidget(self.stock_table)
        columns.addWidget(stock_card, 2)
        self.body.addLayout(columns)

        movements_card = widgets.Card(
            "Movimientos recientes",
            "Los pedidos también generan movimientos automáticos de inventario.",
        )
        self.movements_table = widgets.DataTable(
            ["Fecha", "Producto", "Cambio", "Stock final", "Motivo", "Nota"], stretch_column=5
        )
        self.movements_table.setMinimumHeight(220)
        movements_card.body.addWidget(self.movements_table)
        self.body.addWidget(movements_card)
        self.body.addStretch(1)

    # ------------------------------------------------------------- carga
    def refresh(self) -> None:
        self.banner.clear()
        self.adjust_banner.clear()
        self._reload_data()

    def _reload_data(self) -> bool:
        try:
            page_data = self.api.get("/admin/products", {"page": 1, "page_size": 100})
            movements = self.api.get("/admin/inventory/movements", {"limit": 100})
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return False
            self.banner.show_message(exc.message, "error")
            return False
        self.products = list(page_data.get("items", []))
        self.movements = list(movements)
        self._products_by_id = {int(item["id"]): item for item in self.products}
        self._apply_products()
        self._apply_movements()
        return True

    def _apply_products(self) -> None:
        current_id = self.product_combo.currentData()
        self.product_combo.blockSignals(True)
        self.product_combo.clear()
        rows: list[list[Any]] = []
        units = 0
        low_count = 0
        out_count = 0
        for product in self.products:
            stock = int(product.get("stock", 0))
            units += stock
            if product.get("is_active") and product.get("is_low_stock"):
                low_count += 1
            if stock <= 0:
                out_count += 1
            self.product_combo.addItem(
                f"{product.get('name', '')} · {stock} uds.", product.get("id")
            )
            category = product.get("category") or {}
            if not product.get("is_active", True):
                state_cell = widgets.BadgeSpec("Inactivo", "neutral")
            elif stock <= 0:
                state_cell = widgets.BadgeSpec("Agotado", "danger")
            elif product.get("is_low_stock"):
                state_cell = widgets.BadgeSpec("Stock bajo", "warning")
            else:
                state_cell = widgets.BadgeSpec("Disponible", "success")
            rows.append(
                [
                    product.get("name", ""),
                    f"{category.get('icon') or ''} {category.get('name', '')}".strip() or "—",
                    widgets.BadgeSpec(
                        f"{stock} uds.",
                        "danger"
                        if stock <= 0
                        else ("warning" if product.get("is_low_stock") else "success"),
                    ),
                    str(product.get("low_stock_threshold", 0)),
                    state_cell,
                ]
            )
        index = self.product_combo.findData(current_id) if current_id is not None else -1
        self.product_combo.setCurrentIndex(index if index >= 0 else (0 if self.products else -1))
        self.product_combo.blockSignals(False)

        self.stock_table.blockSignals(True)
        self.stock_table.set_rows(rows, data=self.products)
        self.stock_table.blockSignals(False)

        self.kpi_total.set_value(str(len(self.products)))
        self.kpi_units.set_value(str(units))
        self.kpi_low.set_value(str(low_count), "Productos activos en o bajo el umbral")
        self.kpi_out.set_value(str(out_count))
        self.adjust_button.setEnabled(bool(self.products))
        self._update_preview()

    def _apply_movements(self) -> None:
        rows = []
        for movement in self.movements:
            delta = int(movement.get("delta", 0))
            product = movement.get("product") or {}
            reason = str(movement.get("reason", ""))
            rows.append(
                [
                    format_datetime(movement.get("created_at")),
                    product.get("name", "—"),
                    f"+{delta}" if delta > 0 else str(delta),
                    str(movement.get("stock_after", 0)),
                    INVENTORY_REASON_LABELS.get(reason, reason),
                    movement.get("note") or "—",
                ]
            )
        self.movements_table.set_rows(rows)

    # ------------------------------------------------------------ eventos
    def _selected_product(self) -> dict[str, Any] | None:
        product_id = self.product_combo.currentData()
        return self._products_by_id.get(int(product_id)) if product_id is not None else None

    def _update_preview(self, *_: Any) -> None:
        product = self._selected_product()
        if product is None:
            self.preview_label.setText("Stock resultante: —")
            return
        stock = int(product.get("stock", 0))
        quantity = int(self.quantity_spin.value())
        delta = quantity if self.mode_in.isChecked() else -quantity
        result = stock + delta
        if result < 0:
            self.preview_label.setText(
                f"Stock resultante: {result} · supera las {stock} unidades disponibles"
            )
        else:
            self.preview_label.setText(f"Stock resultante: {result} unidades")

    def _on_stock_selected(self) -> None:
        product = self.stock_table.selected_data()
        if isinstance(product, dict):
            index = self.product_combo.findData(product.get("id"))
            if index >= 0:
                self.product_combo.setCurrentIndex(index)

    def _apply_adjust(self) -> None:
        self.adjust_banner.clear()
        product = self._selected_product()
        if product is None:
            self.adjust_banner.show_message(
                "Selecciona un producto para ajustar su inventario.", "info"
            )
            return
        quantity = int(self.quantity_spin.value())
        delta = quantity if self.mode_in.isChecked() else -quantity
        note = self.note_input.text().strip() or None
        self.adjust_button.setEnabled(False)
        try:
            movement = self.api.post(
                "/admin/inventory/adjust",
                {"product_id": product["id"], "delta": delta, "note": note},
            )
        except ApiClientError as exc:
            self.adjust_button.setEnabled(True)
            if self.check_auth_error(exc):
                return
            self.adjust_banner.show_message(exc.message, "error")
            return
        name = (movement.get("product") or {}).get("name", product.get("name", ""))
        self.adjust_banner.show_message(
            f"Stock de «{name}» actualizado. Unidades disponibles: "
            f"{movement.get('stock_after', 0)}.",
            "success",
        )
        self.note_input.clear()
        self.quantity_spin.setValue(1)
        self._reload_data()
