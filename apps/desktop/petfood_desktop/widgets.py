"""Componentes visuales reutilizables (tarjetas, tablas, badges, campos y avisos)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QRectF, QSize, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFontMetrics, QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLayout,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


@dataclass(frozen=True)
class BadgeSpec:
    """Celda de tabla que se dibuja como etiqueta de color."""

    text: str
    tone: str = "neutral"


def repolish(widget: QWidget) -> None:
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


def button(
    text: str,
    variant: str | None = None,
    *,
    on_click: Any = None,
    tooltip: str | None = None,
) -> QPushButton:
    btn = QPushButton(text)
    if variant:
        btn.setProperty("variant", variant)
    if tooltip:
        btn.setToolTip(tooltip)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if on_click is not None:
        btn.clicked.connect(on_click)
    return btn


def badge_label(text: str, tone: str = "neutral") -> QLabel:
    label = QLabel(text)
    label.setProperty("role", "badge")
    label.setProperty("tone", tone)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    return label


def set_badge(label: QLabel, text: str, tone: str = "neutral") -> None:
    label.setText(text)
    label.setProperty("tone", tone)
    repolish(label)


def clear_layout(layout: QLayout | None) -> None:
    if layout is None:
        return
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.deleteLater()
        child = item.layout()
        if child is not None:
            clear_layout(child)


class Card(QFrame):
    """Tarjeta blanca con borde suave y encabezado opcional."""

    def __init__(
        self, title: str | None = None, hint: str | None = None, parent: QWidget | None = None
    ):
        super().__init__(parent)
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(20, 18, 20, 18)
        self.body.setSpacing(10)
        self.actions_layout: QHBoxLayout | None = None
        self.title_label: QLabel | None = None
        self.hint_label: QLabel | None = None
        if title:
            header = QHBoxLayout()
            header.setSpacing(10)
            texts = QVBoxLayout()
            texts.setSpacing(2)
            self.title_label = QLabel(title)
            self.title_label.setProperty("role", "cardTitle")
            texts.addWidget(self.title_label)
            if hint:
                self.hint_label = QLabel(hint)
                self.hint_label.setProperty("role", "cardHint")
                self.hint_label.setWordWrap(True)
                texts.addWidget(self.hint_label)
            header.addLayout(texts, 1)
            self.actions_layout = QHBoxLayout()
            self.actions_layout.setSpacing(8)
            header.addLayout(self.actions_layout)
            self.body.addLayout(header)

    def add_action(self, widget: QWidget) -> None:
        if self.actions_layout is None:
            self.actions_layout = QHBoxLayout()
            self.body.insertLayout(0, self.actions_layout)
        self.actions_layout.addWidget(widget)


class KpiCard(QFrame):
    """Tarjeta de indicador con título, valor y nota."""

    def __init__(self, title: str, value: str = "—", hint: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("kpiCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(4)
        self.title_label = QLabel(title)
        self.title_label.setProperty("role", "kpiTitle")
        self.value_label = QLabel(value)
        self.value_label.setProperty("role", "kpiValue")
        self.hint_label = QLabel(hint)
        self.hint_label.setProperty("role", "kpiHint")
        self.hint_label.setWordWrap(True)
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.hint_label)

    def set_value(self, value: str, hint: str | None = None) -> None:
        self.value_label.setText(value)
        if hint is not None:
            self.hint_label.setText(hint)


class PageHeader(QWidget):
    """Encabezado de página con título, descripción y acciones a la derecha."""

    def __init__(self, title: str, subtitle: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        texts = QVBoxLayout()
        texts.setSpacing(2)
        self.title_label = QLabel(title)
        self.title_label.setProperty("role", "h1")
        texts.addWidget(self.title_label)
        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setProperty("role", "subtitle")
        self.subtitle_label.setWordWrap(True)
        if not subtitle:
            self.subtitle_label.hide()
        texts.addWidget(self.subtitle_label)
        layout.addLayout(texts, 1)
        self._actions = QHBoxLayout()
        self._actions.setSpacing(8)
        layout.addLayout(self._actions)

    def add_action(self, widget: QWidget) -> None:
        self._actions.addWidget(widget)


class Field(QWidget):
    """Etiqueta + control + texto de ayuda + mensaje de error."""

    def __init__(
        self,
        label: str,
        control: QWidget,
        hint: str | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.control = control
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.label = QLabel(label)
        self.label.setProperty("role", "fieldLabel")
        layout.addWidget(self.label)
        layout.addWidget(control)
        if hint:
            hint_label = QLabel(hint)
            hint_label.setProperty("role", "muted")
            hint_label.setWordWrap(True)
            layout.addWidget(hint_label)
        self.error_label = QLabel("")
        self.error_label.setProperty("role", "fieldError")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        layout.addWidget(self.error_label)

    def set_error(self, message: str | None) -> None:
        self.error_label.setText(message or "")
        self.error_label.setVisible(bool(message))
        self.control.setProperty("invalid", bool(message))
        repolish(self.control)


class Banner(QLabel):
    """Aviso en línea (error, éxito, información)."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("notice")
        self.setWordWrap(True)
        self.setProperty("noticeTone", "info")
        self.hide()

    def show_message(self, text: str, tone: str = "info") -> None:
        self.setText(text)
        self.setProperty("noticeTone", tone)
        repolish(self)
        self.show()

    def clear(self) -> None:
        self.setText("")
        self.hide()


def _badge_cell(spec: BadgeSpec) -> QWidget:
    wrapper = QWidget()
    wrapper.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
    layout = QHBoxLayout(wrapper)
    layout.setContentsMargins(8, 0, 8, 0)
    layout.setSpacing(0)
    label = badge_label(spec.text, spec.tone)
    label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
    layout.addWidget(label, 0, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
    return wrapper


class DataTable(QTableWidget):
    """Tabla de solo lectura con filas seleccionables y datos asociados por fila."""

    def __init__(
        self,
        headers: list[str],
        *,
        stretch_column: int | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(0, len(headers), parent)
        self.setHorizontalHeaderLabels(headers)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(42)
        self.horizontalHeader().setHighlightSections(False)
        self.horizontalHeader().setMinimumSectionSize(70)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        if stretch_column is not None:
            header.setSectionResizeMode(stretch_column, QHeaderView.ResizeMode.Stretch)
            header.setStretchLastSection(False)
        else:
            header.setStretchLastSection(True)
        self._data: list[Any] = []

    def set_rows(self, rows: list[list[Any]], data: list[Any] | None = None) -> None:
        """Reemplaza el contenido. Cada celda puede ser texto o BadgeSpec."""
        self.setUpdatesEnabled(False)
        self.blockSignals(True)
        self.clearContents()
        self.setRowCount(len(rows))
        self._data = list(data) if data is not None else []
        metrics = QFontMetrics(self.font())
        for row_index, row in enumerate(rows):
            for column_index, cell in enumerate(row):
                if isinstance(cell, BadgeSpec):
                    # La etiqueta se dibuja como widget de celda; el ítem queda vacío pero
                    # declara un tamaño mínimo para que la columna no recorte la etiqueta.
                    self.setCellWidget(row_index, column_index, _badge_cell(cell))
                    item = QTableWidgetItem("")
                    badge_width = metrics.horizontalAdvance(cell.text) + 64
                    item.setData(Qt.ItemDataRole.SizeHintRole, QSize(badge_width, 34))
                else:
                    item = QTableWidgetItem("" if cell is None else str(cell))
                if column_index == 0 and data is not None:
                    item.setData(Qt.ItemDataRole.UserRole, data[row_index])
                self.setItem(row_index, column_index, item)
        self.clearSelection()
        self.setCurrentCell(-1, -1)
        self.blockSignals(False)
        self.setUpdatesEnabled(True)

    def selected_data(self) -> Any:
        indexes = self.selectionModel().selectedRows() if self.selectionModel() else []
        if not indexes:
            return None
        row = indexes[0].row()
        if 0 <= row < len(self._data):
            return self._data[row]
        item = self.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def select_first(self) -> None:
        if self.rowCount() > 0:
            self.selectRow(0)


def confirm(
    parent: QWidget | None,
    title: str,
    text: str,
    confirm_text: str = "Confirmar",
    cancel_text: str = "Cancelar",
    *,
    destructive: bool = False,
) -> bool:
    """Diálogo de confirmación con botones en español (patcheable en pruebas)."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning if destructive else QMessageBox.Icon.Question)
    box.setWindowTitle(title)
    box.setText(text)
    confirm_button = box.addButton(confirm_text, QMessageBox.ButtonRole.AcceptRole)
    cancel_button = box.addButton(cancel_text, QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(cancel_button)
    box.exec()
    return box.clickedButton() is confirm_button


def show_error(
    parent: QWidget | None, message: str, title: str = "No se pudo completar la operación"
) -> None:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(title)
    box.setText(message)
    box.addButton("Entendido", QMessageBox.ButtonRole.AcceptRole)
    box.exec()


def show_info(parent: QWidget | None, message: str, title: str = "PetFood Hub") -> None:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Information)
    box.setWindowTitle(title)
    box.setText(message)
    box.addButton("Aceptar", QMessageBox.ButtonRole.AcceptRole)
    box.exec()


def open_url(url: str) -> bool:
    return QDesktopServices.openUrl(QUrl(url))


def open_folder(path: str) -> bool:
    return QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def pixmap_from_png(data: bytes) -> QPixmap:
    pixmap = QPixmap()
    pixmap.loadFromData(data, "PNG")
    return pixmap


class BarChart(QWidget):
    """Gráfico de barras verticales sencillo para las ventas de la semana."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(200)
        self._items: list[tuple[str, float, str, bool]] = []

    def set_items(self, items: list[tuple[str, float, str, bool]]) -> None:
        """items: (etiqueta, valor relativo, texto sobre la barra, resaltar)."""
        self._items = list(items)
        self.update()

    def has_data(self) -> bool:
        return bool(self._items) and any(value > 0 for _, value, _, _ in self._items)

    def paintEvent(self, event) -> None:  # noqa: N802 - API de Qt
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor("#ffffff"))
        width = float(self.width())
        height = float(self.height())
        if not self._items or not self.has_data():
            painter.setPen(QColor("#48605f"))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "Aún no hay ventas pagadas en los últimos 7 días.",
            )
            painter.end()
            return

        font = painter.font()
        font.setPointSize(8)
        painter.setFont(font)
        margin_x = 16.0
        top = 24.0
        baseline = height - 34.0
        max_value = max(value for _, value, _, _ in self._items) or 1.0
        slot = (width - 2 * margin_x) / len(self._items)
        bar_width = min(42.0, slot * 0.55)
        painter.setPen(QColor("#d5f1ec"))
        painter.drawLine(int(margin_x), int(baseline), int(width - margin_x), int(baseline))

        for index, (label, value, top_text, highlight) in enumerate(self._items):
            center_x = margin_x + slot * index + slot / 2
            bar_height = max(4.0, (baseline - top) * (value / max_value)) if value > 0 else 4.0
            bar_top = baseline - bar_height
            rect = QRectF(center_x - bar_width / 2, bar_top, bar_width, bar_height)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#f97316") if highlight else QColor("#14b8a6"))
            if value > 0:
                painter.drawRoundedRect(rect, 6.0, 6.0)
            else:
                painter.setBrush(QColor("#e6f7f4"))
                painter.drawRoundedRect(rect, 3.0, 3.0)

            painter.setPen(QColor("#0f2e2f" if highlight else "#48605f"))
            painter.drawText(
                QRectF(center_x - slot / 2, 2.0, slot, 18.0),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
                top_text,
            )
            painter.setPen(QColor("#48605f"))
            painter.drawText(
                QRectF(center_x - slot / 2, baseline + 6.0, slot, 20.0),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                label,
            )
        painter.end()
