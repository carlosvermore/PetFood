"""Página «Auditoría»: bitácora de acciones sensibles del sistema."""

from __future__ import annotations

import json
from typing import Any

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QWidget

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from ..formatting import format_datetime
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
}


class AuditPage(BasePage):
    def __init__(self, api: DesktopApi, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.api = api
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
            detail_text = "—"
            if detail:
                try:
                    detail_text = json.dumps(detail, ensure_ascii=False, sort_keys=True)
                except (TypeError, ValueError):
                    detail_text = str(detail)
                if len(detail_text) > 90:
                    detail_text = detail_text[:87] + "…"
            rows.append(
                [
                    format_datetime(log.get("created_at")),
                    log.get("actor_email") or "Sistema",
                    widgets.BadgeSpec(action, ACTION_TONES.get(action, "brand")),
                    f"{entity_name} #{entity_id}" if entity_id else entity_name,
                    detail_text,
                ]
            )
        self.table.set_rows(rows, data=self.logs)
        count = len(self.logs)
        self.count_label.setText(f"{count} {'evento' if count == 1 else 'eventos'}")
