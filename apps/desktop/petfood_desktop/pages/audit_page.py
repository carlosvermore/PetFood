"""Página «Auditoría»: bitácora de acciones sensibles del sistema."""

from __future__ import annotations

import json
from typing import Any

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QWidget

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from ..formatting import (
    CurrencyFormatter,
    audit_action_label,
    audit_entity_label,
    format_audit_detail,
    format_datetime,
)
from .base import BasePage

ENTITY_OPTIONS = [
    ("Todas las entidades", ""),
    ("Pedidos", "order"),
    ("Productos", "product"),
    ("Categorías", "category"),
    ("Usuarios", "user"),
    ("Direcciones", "address"),
    ("Configuración", "store_config"),
]

ACTION_TONES = {
    "order.created": "info",
    "order.status_changed": "brand",
    "order.cancelled_by_customer": "danger",
    "order.payment_marked_paid": "success",
    "product.created": "success",
    "product.updated": "warning",
    "product.image_uploaded": "warning",
    "product.deleted": "danger",
    "product.deactivated": "neutral",
    "category.created": "success",
    "category.updated": "warning",
    "category.deleted": "danger",
    "inventory.adjusted": "violet",
    "settings.updated": "brand",
    "user.created": "success",
    "user.updated": "warning",
    "auth.login": "neutral",
    "auth.registered": "neutral",
    "auth.profile_updated": "neutral",
    "auth.password_changed": "neutral",
    "address.created": "success",
    "address.updated": "warning",
    "address.deleted": "danger",
    "demo.seeded": "brand",
}


class AuditPage(BasePage):
    def __init__(
        self,
        api: DesktopApi,
        currency: CurrencyFormatter | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.currency = currency if currency is not None else CurrencyFormatter()
        if currency is None:
            self.currency.load(api)
        self.logs: list[dict[str, Any]] = []
        self._build_ui()

    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Auditoría",
            "Registro de las acciones sensibles realizadas en el sistema: quién hizo qué y cuándo.",
        )
        self.refresh_button = widgets.button("Actualizar", "primary", on_click=self.refresh)
        header.add_action(self.refresh_button)
        self.body.addWidget(header)

        self.banner = widgets.Banner()
        self.body.addWidget(self.banner)

        filters = widgets.Card()
        filters.body.setContentsMargins(16, 12, 16, 12)
        row = QHBoxLayout()
        row.setSpacing(10)
        entity_label = QLabel("ENTIDAD")
        entity_label.setProperty("role", "fieldLabel")
        self.entity_combo = QComboBox()
        for label, value in ENTITY_OPTIONS:
            self.entity_combo.addItem(label, value)
        self.entity_combo.setMinimumWidth(190)
        self.entity_combo.currentIndexChanged.connect(self.refresh)
        limit_label = QLabel("LÍMITE")
        limit_label.setProperty("role", "fieldLabel")
        self.limit_combo = QComboBox()
        for limit in ("50", "150", "500"):
            self.limit_combo.addItem(f"{limit} registros", limit)
        self.limit_combo.setCurrentIndex(1)
        self.limit_combo.currentIndexChanged.connect(self.refresh)
        self.count_label = QLabel("")
        self.count_label.setProperty("role", "muted")
        row.addWidget(entity_label)
        row.addWidget(self.entity_combo)
        row.addWidget(limit_label)
        row.addWidget(self.limit_combo)
        row.addStretch(1)
        row.addWidget(self.count_label)
        filters.body.addLayout(row)
        self.body.addWidget(filters)

        table_card = widgets.Card()
        table_card.body.setContentsMargins(6, 6, 6, 6)
        self.table = widgets.DataTable(
            ["Fecha", "Actor", "Acción", "Entidad", "Detalle"], stretch_column=4
        )
        self.table.setMinimumHeight(380)
        table_card.body.addWidget(self.table)
        self.body.addWidget(table_card)
        self.body.addStretch(1)

    def refresh(self) -> None:
        self.banner.clear()
        entity = self.entity_combo.currentData() or None
        limit = int(self.limit_combo.currentData() or 150)
        try:
            logs = self.api.get("/admin/audit-logs", {"entity": entity, "limit": limit})
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.logs = list(logs)
        rows: list[list[Any]] = []
        for log in self.logs:
            action = str(log.get("action", ""))
            entity_name = str(log.get("entity", ""))
            entity_id = log.get("entity_id")
            detail = log.get("detail")
            detail_data = detail if isinstance(detail, dict) else {}
            detail_text = format_audit_detail(action, detail_data, self.currency)
            entity_text = audit_entity_label(entity_name)
            if entity_id:
                entity_text = f"{entity_text} #{entity_id}"
            rows.append(
                [
                    format_datetime(log.get("created_at")),
                    log.get("actor_email") or "Sistema",
                    widgets.BadgeSpec(
                        audit_action_label(action), ACTION_TONES.get(action, "brand")
                    ),
                    entity_text,
                    detail_text,
                ]
            )
        self.table.set_rows(rows, data=self.logs)
        self._apply_tooltips()
        count = len(self.logs)
        self.count_label.setText(f"{count} {'evento' if count == 1 else 'eventos'}")

    def _apply_tooltips(self) -> None:
        """Conserva el código original y el JSON completo al pasar el cursor."""
        for row, log in enumerate(self.logs):
            action_item = self.table.item(row, 2)
            if action_item is not None:
                action_item.setToolTip(str(log.get("action", "")))
            entity_item = self.table.item(row, 3)
            if entity_item is not None:
                entity_item.setToolTip(str(log.get("entity", "")))
            detail = log.get("detail")
            detail_item = self.table.item(row, 4)
            if detail_item is not None and isinstance(detail, dict) and detail:
                detail_item.setToolTip(json.dumps(detail, ensure_ascii=False, sort_keys=True))
