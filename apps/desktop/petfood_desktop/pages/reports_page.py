"""Página «Reportes»: exportación del historial de pedidos a CSV."""

from __future__ import annotations

from datetime import date, timedelta
from functools import partial
from pathlib import Path
from typing import Any

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox,
    QDateEdit,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from .base import BasePage

CSV_COLUMNS = [
    ("codigo", "Código único del pedido (PF-año-secuencia)."),
    ("fecha_utc", "Fecha y hora de creación en UTC (ISO 8601)."),
    ("cliente / correo", "Nombre y correo electrónico del cliente."),
    ("estado", "Estado actual del pedido."),
    ("entrega", "DELIVERY (domicilio) o PICKUP (recogida)."),
    ("metodo_pago", "CASH (efectivo) o TRANSFER (transferencia)."),
    ("estado_pago", "PENDING, PAID o REFUNDED."),
    ("subtotal / envio / total", "Importes monetarios del pedido."),
    ("moneda", "Código ISO de la moneda (COP por defecto)."),
    ("unidades", "Total de unidades incluidas en el pedido."),
]


class ReportsPage(BasePage):
    def __init__(self, api: DesktopApi, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.api = api
        self.last_saved_path: Path | None = None
        self.preset_buttons: dict[str, Any] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Reportes de ventas",
            "Descarga el histórico de pedidos en CSV, compatible con Excel, LibreOffice y "
            "Google Sheets.",
        )
        self.body.addWidget(header)

        self.banner = widgets.Banner()
        self.body.addWidget(self.banner)

        export_card = widgets.Card(
            "Exportar pedidos",
            "Elige un rango de fechas (UTC) o descarga todo el histórico.",
        )

        presets_row = QHBoxLayout()
        presets_row.setSpacing(8)
        for label, days in (
            ("Hoy", 0),
            ("Últimos 7 días", 6),
            ("Últimos 30 días", 29),
            ("Todo el histórico", None),
        ):
            btn = widgets.button(label, on_click=partial(self._apply_preset, days))
            self.preset_buttons[label] = btn
            presets_row.addWidget(btn)
        presets_row.addStretch(1)
        export_card.body.addLayout(presets_row)

        dates_row = QHBoxLayout()
        dates_row.setSpacing(14)
        today = QDate.currentDate()
        from_box = QWidget()
        from_layout = QVBoxLayout(from_box)
        from_layout.setContentsMargins(0, 0, 0, 0)
        from_layout.setSpacing(4)
        from_label = QLabel("DESDE")
        from_label.setProperty("role", "fieldLabel")
        self.from_edit = QDateEdit()
        self.from_edit.setCalendarPopup(True)
        self.from_edit.setDisplayFormat("yyyy-MM-dd")
        self.from_edit.setDate(today.addDays(-29))
        from_layout.addWidget(from_label)
        from_layout.addWidget(self.from_edit)

        to_box = QWidget()
        to_layout = QVBoxLayout(to_box)
        to_layout.setContentsMargins(0, 0, 0, 0)
        to_layout.setSpacing(4)
        to_label = QLabel("HASTA")
        to_label.setProperty("role", "fieldLabel")
        self.to_edit = QDateEdit()
        self.to_edit.setCalendarPopup(True)
        self.to_edit.setDisplayFormat("yyyy-MM-dd")
        self.to_edit.setDate(today)
        to_layout.addWidget(to_label)
        to_layout.addWidget(self.to_edit)

        dates_row.addWidget(from_box)
        dates_row.addWidget(to_box)
        dates_row.addStretch(1)
        export_card.body.addLayout(dates_row)

        self.all_dates_check = QCheckBox("Exportar todo el histórico (sin filtro de fechas)")
        self.all_dates_check.toggled.connect(self._toggle_all_dates)
        export_card.body.addWidget(self.all_dates_check)

        hint = QLabel(
            "Si eliges «Todo el histórico» se exportan todos los pedidos sin importar la fecha. "
            "El archivo incluye BOM UTF-8 para abrirse correctamente en Excel."
        )
        hint.setProperty("role", "muted")
        hint.setWordWrap(True)
        export_card.body.addWidget(hint)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        self.download_button = widgets.button("Descargar CSV", "primary", on_click=self._download)
        actions.addWidget(self.download_button)
        self.last_saved_label = QLabel("")
        self.last_saved_label.setProperty("role", "muted")
        self.last_saved_label.setWordWrap(True)
        actions.addWidget(self.last_saved_label, 1)
        export_card.body.addLayout(actions)
        self.body.addWidget(export_card)

        info_card = widgets.Card(
            "¿Qué incluye el archivo?",
            "Cada exportación queda registrada en la bitácora de auditoría para fines de "
            "control interno.",
        )
        self.columns_table = widgets.DataTable(["Columna", "Descripción"], stretch_column=1)
        self.columns_table.setMinimumHeight(260)
        self.columns_table.set_rows([[name, description] for name, description in CSV_COLUMNS])
        info_card.body.addWidget(self.columns_table)
        self.body.addWidget(info_card)

        practices_card = widgets.Card("Buenas prácticas")
        practices = QLabel(
            "• Descarga el reporte al final de cada semana o mes y guárdalo como respaldo de "
            "tus ventas.\n"
            "• Crea tablas dinámicas por estado, método de pago o cliente en tu hoja de cálculo.\n"
            "• Este reporte no reemplaza los respaldos completos de la base de datos, que puedes "
            "crear desde la sección Servidor."
        )
        practices.setProperty("role", "muted")
        practices.setWordWrap(True)
        practices_card.body.addWidget(practices)
        self.body.addWidget(practices_card)
        self.body.addStretch(1)

    # ------------------------------------------------------------ presets
    def _toggle_all_dates(self, checked: bool) -> None:
        self.from_edit.setEnabled(not checked)
        self.to_edit.setEnabled(not checked)

    def _apply_preset(self, days: int | None) -> None:
        today = date.today()
        if days is None:
            self.all_dates_check.setChecked(True)
            return
        self.all_dates_check.setChecked(False)
        start = today - timedelta(days=days)
        self.from_edit.setDate(QDate(start.year, start.month, start.day))
        self.to_edit.setDate(QDate(today.year, today.month, today.day))

    def _download(self) -> None:
        self.banner.clear()
        all_dates = self.all_dates_check.isChecked()
        date_from = None if all_dates else self.from_edit.date().toString("yyyy-MM-dd")
        date_to = None if all_dates else self.to_edit.date().toString("yyyy-MM-dd")
        if date_from and date_to and date_from > date_to:
            self.banner.show_message(
                "La fecha inicial no puede ser posterior a la fecha final.", "error"
            )
            return
        self.download_button.setEnabled(False)
        try:
            content, filename = self.api.download_sales_csv(date_from, date_to)
        except ApiClientError as exc:
            self.download_button.setEnabled(True)
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.download_button.setEnabled(True)

        suggested = str(Path.home() / "Documents" / filename)
        target, _ = QFileDialog.getSaveFileName(
            self, "Guardar reporte CSV", suggested, "Archivos CSV (*.csv)"
        )
        if not target:
            self.banner.show_message("Descarga cancelada.", "info")
            return
        path = Path(target)
        if path.suffix.lower() != ".csv":
            path = path.with_suffix(".csv")
        try:
            path.write_bytes(content)
        except OSError as exc:
            self.banner.show_message(f"No se pudo guardar el archivo: {exc}", "error")
            return
        self.last_saved_path = path
        self.last_saved_label.setText(f"Último archivo guardado: {path}")
        self.banner.show_message(f"Reporte guardado correctamente en {path}", "success")
