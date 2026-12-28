"""Página «Pedidos»: bandeja, detalle, transiciones de estado y registro de pagos."""

from __future__ import annotations

from functools import partial
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from ..formatting import (
    FULFILLMENT_LABELS,
    FULFILLMENT_SHORT,
    NEXT_ACTION_LABELS,
    ORDER_STATUS_LABELS,
    ORDER_STATUS_TONES,
    PAYMENT_METHOD_LABELS,
    PAYMENT_STATUS_LABELS,
    PAYMENT_STATUS_TONES,
    CurrencyFormatter,
    admin_next_statuses,
    format_datetime,
)
from .base import BasePage


class OrdersPage(BasePage):
    def __init__(
        self, api: DesktopApi, currency: CurrencyFormatter, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.currency = currency
        self.orders: list[dict[str, Any]] = []
        self.selected: dict[str, Any] | None = None
        self.action_buttons: dict[str, QPushButton] = {}
        self.pay_button: QPushButton | None = None
        self._build_ui()

    # ------------------------------------------------------------------ UI
    def _panel(self, title: str) -> tuple[QFrame, QLabel]:
        frame = QFrame()
        frame.setObjectName("softPanel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)
        caption = QLabel(title)
        caption.setProperty("role", "fieldLabel")
        content = QLabel("—")
        content.setWordWrap(True)
        content.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(caption)
        layout.addWidget(content)
        return frame, content

    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Pedidos",
            "Revisa los pedidos entrantes, avanza su estado y registra pagos en efectivo o "
            "transferencia.",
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
        self.status_combo = QComboBox()
        self.status_combo.addItem("Todos los estados", "")
        for value, label in ORDER_STATUS_LABELS.items():
            self.status_combo.addItem(label, value)
        self.status_combo.currentIndexChanged.connect(self._apply_filters)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por código, cliente o correo…")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.returnPressed.connect(self._apply_filters)
        self.search_button = widgets.button("Buscar", "primary", on_click=self._apply_filters)
        self.clear_button = widgets.button("Limpiar", "ghost", on_click=self._clear_filters)
        row.addWidget(self.status_combo)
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
            ["Código", "Fecha", "Cliente", "Entrega", "Ítems", "Total", "Estado", "Pago"],
            stretch_column=2,
        )
        self.table.setMinimumHeight(250)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        table_card.body.addWidget(self.table)
        self.body.addWidget(table_card)

        detail = widgets.Card("Detalle del pedido")
        self.detail_title = QLabel("Selecciona un pedido para ver su detalle.")
        self.detail_title.setProperty("role", "h2")
        detail.body.addWidget(self.detail_title)

        self.detail_banner = widgets.Banner()
        detail.body.addWidget(self.detail_banner)

        panels = QHBoxLayout()
        panels.setSpacing(10)
        self.customer_panel, self.customer_label = self._panel("CLIENTE")
        self.delivery_panel, self.delivery_label = self._panel("ENTREGA")
        self.payment_panel, self.payment_label = self._panel("PAGO")
        panels.addWidget(self.customer_panel, 1)
        panels.addWidget(self.delivery_panel, 2)
        panels.addWidget(self.payment_panel, 1)
        detail.body.addLayout(panels)

        self.notes_label = QLabel("")
        self.notes_label.setWordWrap(True)
        self.notes_label.setStyleSheet(
            "background: #fff7ed; color: #92400e; border: 1px solid #fed7aa; "
            "border-radius: 10px; padding: 9px 12px; font-weight: 600;"
        )
        self.notes_label.hide()
        detail.body.addWidget(self.notes_label)

        lists_row = QHBoxLayout()
        lists_row.setSpacing(14)
        items_col = QVBoxLayout()
        items_caption = QLabel("Productos del pedido")
        items_caption.setProperty("role", "cardTitle")
        items_col.addWidget(items_caption)
        self.items_table = widgets.DataTable(
            ["Producto", "Cant.", "Precio unitario", "Subtotal"], stretch_column=0
        )
        self.items_table.setMinimumHeight(150)
        items_col.addWidget(self.items_table)
        self.total_label = QLabel("")
        self.total_label.setProperty("role", "muted")
        items_col.addWidget(self.total_label)
        lists_row.addLayout(items_col, 3)

        history_col = QVBoxLayout()
        history_caption = QLabel("Historial de estados")
        history_caption.setProperty("role", "cardTitle")
        history_col.addWidget(history_caption)
        self.history_table = widgets.DataTable(["Fecha", "Cambio", "Nota"], stretch_column=2)
        self.history_table.setMinimumHeight(150)
        history_col.addWidget(self.history_table)
        lists_row.addLayout(history_col, 2)
        detail.body.addLayout(lists_row)

        self.actions_frame = QFrame()
        self.actions_frame.setObjectName("softPanel")
        actions_layout = QVBoxLayout(self.actions_frame)
        actions_layout.setContentsMargins(14, 12, 14, 12)
        actions_layout.setSpacing(8)
        note_row = QHBoxLayout()
        note_row.setSpacing(8)
        note_caption = QLabel("Nota para el historial (opcional)")
        note_caption.setProperty("role", "fieldLabel")
        self.note_input = QLineEdit()
        self.note_input.setPlaceholderText("Ej.: cliente confirmó por teléfono, pago verificado…")
        self.note_input.setMaxLength(300)
        note_row.addWidget(note_caption)
        note_row.addWidget(self.note_input, 1)
        actions_layout.addLayout(note_row)
        self.action_buttons_row = QHBoxLayout()
        self.action_buttons_row.setSpacing(8)
        actions_layout.addLayout(self.action_buttons_row)
        self.action_hint = QLabel("")
        self.action_hint.setProperty("role", "muted")
        self.action_hint.setWordWrap(True)
        actions_layout.addWidget(self.action_hint)
        detail.body.addWidget(self.actions_frame)

        self.detail_card = detail
        self.body.addWidget(detail)
        self.body.addStretch(1)
        self._clear_detail()

    # ------------------------------------------------------------- datos
    def refresh(self) -> None:
        self.banner.clear()
        self._load()

    def _apply_filters(self) -> None:
        self.selected = None
        self.detail_banner.clear()
        self._load()

    def _clear_filters(self) -> None:
        self.status_combo.blockSignals(True)
        self.status_combo.setCurrentIndex(0)
        self.status_combo.blockSignals(False)
        self.search_input.clear()
        self.selected = None
        self.banner.clear()
        self._load()

    def _load(self, keep_id: int | None = None) -> None:
        status = self.status_combo.currentData() or None
        query = self.search_input.text().strip() or None
        try:
            orders = self.api.get("/admin/orders", {"status": status, "q": query, "limit": 200})
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.orders = list(orders)
        rows: list[list[Any]] = []
        for order in self.orders:
            status_value = str(order.get("status", ""))
            payment_value = str(order.get("payment_status", ""))
            rows.append(
                [
                    order.get("code", ""),
                    format_datetime(order.get("created_at")),
                    (order.get("customer") or {}).get("name", "—"),
                    FULFILLMENT_SHORT.get(order.get("fulfillment_type", ""), "—"),
                    str(order.get("item_count", 0)),
                    self.currency.format(order.get("total_cents", 0)),
                    widgets.BadgeSpec(
                        ORDER_STATUS_LABELS.get(status_value, status_value),
                        ORDER_STATUS_TONES.get(status_value, "neutral"),
                    ),
                    widgets.BadgeSpec(
                        PAYMENT_STATUS_LABELS.get(payment_value, payment_value),
                        PAYMENT_STATUS_TONES.get(payment_value, "neutral"),
                    ),
                ]
            )
        self.table.blockSignals(True)
        self.table.set_rows(rows, data=self.orders)
        target_id = keep_id if keep_id is not None else (self.selected or {}).get("id")
        target_row = next(
            (index for index, order in enumerate(self.orders) if order.get("id") == target_id), None
        )
        if target_row is None and self.orders:
            target_row = 0
        if target_row is not None:
            self.table.selectRow(target_row)
        self.table.blockSignals(False)

        total = len(self.orders)
        self.count_label.setText(
            f"{total} {'pedido' if total == 1 else 'pedidos'} mostrados"
            + (" · selecciona una fila para gestionar el pedido" if total else "")
        )
        if target_row is not None:
            self._set_detail(self.orders[target_row])
        else:
            self._clear_detail()

    def _on_selection_changed(self) -> None:
        order = self.table.selected_data()
        if isinstance(order, dict):
            if not self.selected or self.selected.get("id") != order.get("id"):
                self.detail_banner.clear()
                self.note_input.clear()
            self._set_detail(order)

    # ------------------------------------------------------------- detalle
    def _clear_detail(self) -> None:
        self.selected = None
        self.detail_title.setText("Selecciona un pedido para ver su detalle.")
        self.customer_label.setText("—")
        self.delivery_label.setText("—")
        self.payment_label.setText("—")
        self.notes_label.hide()
        self.items_table.set_rows([])
        self.history_table.set_rows([])
        self.total_label.setText("")
        self.note_input.clear()
        self.note_input.setEnabled(False)
        widgets.clear_layout(self.action_buttons_row)
        self.action_buttons = {}
        self.pay_button = None
        self.action_hint.setText("No hay pedidos para mostrar con los filtros actuales.")

    def _set_detail(self, order: dict[str, Any]) -> None:
        changed = self.selected is None or self.selected.get("id") != order.get("id")
        self.selected = order
        if changed:
            self.note_input.clear()
            self.detail_banner.clear()
        status = str(order.get("status", ""))
        payment_status = str(order.get("payment_status", ""))
        fulfillment = str(order.get("fulfillment_type", "DELIVERY"))
        customer = order.get("customer") or {}

        self.detail_title.setText(f"Pedido {order.get('code', '')}")
        customer_lines = [
            str(customer.get("name", "—")),
            str(customer.get("email", "—")),
            f"Tel: {customer.get('phone') or '—'}",
        ]
        self.customer_label.setText("\n".join(customer_lines))
        if fulfillment == "DELIVERY":
            delivery_lines = [
                FULFILLMENT_LABELS["DELIVERY"],
                f"{order.get('address_recipient') or '—'}",
                f"{order.get('address_line1') or '—'}, {order.get('address_city') or '—'}",
                f"Tel. {order.get('address_phone') or '—'}",
            ]
            if order.get("address_notes"):
                delivery_lines.append(f"Indicaciones: {order['address_notes']}")
            self.delivery_label.setText("\n".join(delivery_lines))
        else:
            self.delivery_label.setText(
                "Recoger en tienda\nEl cliente recoge su pedido en el local cuando esté listo."
            )

        payment_lines = [
            f"{PAYMENT_METHOD_LABELS.get(order.get('payment_method', ''), '—')} · "
            f"{PAYMENT_STATUS_LABELS.get(payment_status, payment_status)}",
            f"Creado: {format_datetime(order.get('created_at'))}",
        ]
        if order.get("delivered_at"):
            payment_lines.append(f"Entregado: {format_datetime(order.get('delivered_at'))}")
        if order.get("cancelled_at"):
            payment_lines.append(f"Cancelado: {format_datetime(order.get('cancelled_at'))}")
        self.payment_label.setText("\n".join(payment_lines))

        notes = (order.get("notes") or "").strip()
        if notes:
            self.notes_label.setText(f"Notas del cliente: {notes}")
            self.notes_label.show()
        else:
            self.notes_label.hide()

        item_rows = [
            [
                item.get("product_name", ""),
                str(item.get("quantity", 0)),
                self.currency.format(item.get("unit_price_cents", 0)),
                self.currency.format(item.get("line_total_cents", 0)),
            ]
            for item in order.get("items", [])
        ]
        self.items_table.set_rows(item_rows)
        self.total_label.setText(
            f"Subtotal {self.currency.format(order.get('subtotal_cents', 0))} · "
            f"Envío {self.currency.format(order.get('delivery_fee_cents', 0))} · "
            f"Total {self.currency.format(order.get('total_cents', 0))}"
        )

        history_rows = []
        for event in order.get("history", []):
            from_status = event.get("from_status")
            to_status = event.get("to_status", "")
            if from_status:
                change = (
                    f"{ORDER_STATUS_LABELS.get(from_status, from_status)} → "
                    f"{ORDER_STATUS_LABELS.get(to_status, to_status)}"
                )
            else:
                change = f"Creado como {ORDER_STATUS_LABELS.get(to_status, to_status)}"
            history_rows.append(
                [format_datetime(event.get("created_at")), change, event.get("note") or "—"]
            )
        self.history_table.set_rows(history_rows)

        # Acciones disponibles según el estado.
        widgets.clear_layout(self.action_buttons_row)
        self.action_buttons = {}
        self.pay_button = None
        self.note_input.setEnabled(False)
        if status == "CANCELLED":
            reason = order.get("cancellation_reason") or "Sin motivo registrado"
            self.action_hint.setText(
                f"Pedido cancelado: {reason}. El stock fue devuelto al inventario."
            )
            return

        next_statuses = admin_next_statuses(status, fulfillment)
        can_pay = payment_status == "PENDING"
        if not next_statuses and not can_pay:
            self.action_hint.setText(
                "Este pedido está entregado y pagado; no admite más cambios de estado."
            )
            return

        self.note_input.setEnabled(True)
        for next_status in next_statuses:
            if next_status == "CANCELLED":
                variant = "danger"
            elif next_status in {"CONFIRMED", "OUT_FOR_DELIVERY", "DELIVERED"}:
                variant = "primary"
            else:
                variant = "orange"
            btn = widgets.button(
                NEXT_ACTION_LABELS[next_status],
                variant,
                on_click=partial(self._transition, next_status),
            )
            self.action_buttons[next_status] = btn
            self.action_buttons_row.addWidget(btn)
        if can_pay:
            self.pay_button = widgets.button(
                "Registrar pago recibido", "", on_click=self._mark_paid
            )
            self.action_buttons_row.addWidget(self.pay_button)
        if self.action_buttons_row.count() == 0:
            self.action_hint.setText("No hay acciones disponibles para este pedido.")
        else:
            self.action_hint.setText(
                "Registra una nota opcional antes de cambiar el estado. "
                "Cada cambio queda guardado en el historial y en la auditoría."
            )

    # ------------------------------------------------------------ acciones
    def _handle_action_error(self, exc: ApiClientError) -> None:
        if self.check_auth_error(exc):
            return
        self.detail_banner.show_message(exc.message, "error")

    def _transition(self, next_status: str) -> None:
        if not self.selected:
            return
        order_id = self.selected.get("id")
        code = self.selected.get("code", "")
        if next_status == "CANCELLED":
            confirmed = widgets.confirm(
                self,
                "Cancelar pedido",
                f"¿Confirmas la cancelación del pedido {code}? El stock de los productos se "
                "devolverá al inventario y la acción no se puede deshacer.",
                "Cancelar pedido",
                "Conservar pedido",
                destructive=True,
            )
            if not confirmed:
                return
        note = self.note_input.text().strip() or None
        try:
            updated = self.api.post(
                f"/admin/orders/{order_id}/status", {"status": next_status, "note": note}
            )
        except ApiClientError as exc:
            self._handle_action_error(exc)
            return
        self.detail_banner.clear()
        self.note_input.clear()
        self.banner.show_message(
            f"Pedido {updated.get('code', code)}: "
            f"{ORDER_STATUS_LABELS.get(updated.get('status', ''), '').lower()}.",
            "success",
        )
        self.selected = updated
        self._load(keep_id=order_id)

    def _mark_paid(self) -> None:
        if not self.selected:
            return
        order_id = self.selected.get("id")
        note = self.note_input.text().strip() or None
        try:
            updated = self.api.post(f"/admin/orders/{order_id}/payment", {"note": note})
        except ApiClientError as exc:
            self._handle_action_error(exc)
            return
        self.detail_banner.clear()
        self.note_input.clear()
        self.banner.show_message(
            f"Pago del pedido {updated.get('code', '')} registrado correctamente.", "success"
        )
        self.selected = updated
        self._load(keep_id=order_id)
