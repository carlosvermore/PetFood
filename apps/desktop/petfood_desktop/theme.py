"""Paleta y hoja de estilos (QSS) de PetFood Hub."""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

BRAND = "#0f766e"
BRAND_DARK = "#0b3b3e"
BRAND_MID = "#115e59"
BRAND_SOFT = "#f0fdfa"
BRAND_BORDER = "#d5f1ec"
CREAM = "#fffbf5"
ORANGE = "#f97316"
INK = "#0f2e2f"
INK_SOFT = "#48605f"

TONE_COLORS: dict[str, tuple[str, str]] = {
    "success": ("#d1fae5", "#065f46"),
    "warning": ("#fef3c7", "#92400e"),
    "danger": ("#ffe4e6", "#be123c"),
    "info": ("#e0f2fe", "#075985"),
    "violet": ("#ede9fe", "#5b21b6"),
    "indigo": ("#e0e7ff", "#3730a3"),
    "brand": ("#ccfbf1", "#115e59"),
    "neutral": ("#e2e8f0", "#334155"),
}


def build_palette() -> QPalette:
    """Paleta clara fija para que el tema no dependa del modo oscuro de Windows.

    Qt usa una paleta oscura cuando Windows está en modo oscuro; si el QSS solo define
    fondos claros, los textos que no fijan color (por ejemplo las celdas QTableWidget)
    heredan blanco y quedan invisibles sobre blanco.
    """
    palette = QPalette()
    roles = {
        QPalette.ColorRole.Window: CREAM,
        QPalette.ColorRole.WindowText: INK,
        QPalette.ColorRole.Base: "#ffffff",
        QPalette.ColorRole.AlternateBase: "#f8fdfc",
        QPalette.ColorRole.ToolTipBase: BRAND_DARK,
        QPalette.ColorRole.ToolTipText: "#ffffff",
        QPalette.ColorRole.Text: INK,
        QPalette.ColorRole.Button: "#ffffff",
        QPalette.ColorRole.ButtonText: BRAND_MID,
        QPalette.ColorRole.BrightText: "#ffffff",
        QPalette.ColorRole.Light: "#ffffff",
        QPalette.ColorRole.Midlight: "#e6f7f4",
        QPalette.ColorRole.Mid: "#cdeee8",
        QPalette.ColorRole.Dark: "#99d9cf",
        QPalette.ColorRole.Shadow: BRAND_DARK,
        QPalette.ColorRole.Highlight: "#99f6e4",
        QPalette.ColorRole.HighlightedText: BRAND_DARK,
        QPalette.ColorRole.Link: BRAND,
        QPalette.ColorRole.LinkVisited: BRAND_MID,
        QPalette.ColorRole.PlaceholderText: "#7f9a98",
    }
    for role, color in roles.items():
        palette.setColor(role, QColor(color))

    disabled_roles = {
        QPalette.ColorRole.WindowText: "#7f9a98",
        QPalette.ColorRole.Text: "#7f9a98",
        QPalette.ColorRole.ButtonText: "#9ab3b1",
        QPalette.ColorRole.Base: "#f6fbfa",
        QPalette.ColorRole.Button: "#f7fbfa",
        QPalette.ColorRole.Highlight: "#e2e8f0",
        QPalette.ColorRole.HighlightedText: "#7f9a98",
    }
    for role, color in disabled_roles.items():
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(color))
    return palette


def apply_theme(app: QApplication) -> None:
    """Aplica la paleta clara y la hoja de estilos de PetFood Hub."""
    app.setPalette(build_palette())
    app.setStyleSheet(STYLESHEET)


STYLESHEET = """
* {
    font-family: "Segoe UI", "Nunito", "Noto Sans", Arial, sans-serif;
    outline: none;
}
QMainWindow, QDialog, QWidget#pageRoot {
    background-color: #fffbf5;
    color: #0f2e2f;
}
QWidget#contentArea {
    background-color: #fffbf5;
}
QFrame#sidebar {
    background-color: #0b3b3e;
    border: none;
}
QFrame#sidebar QLabel {
    color: #ccfbf1;
    background: transparent;
}
QLabel#sidebarLogo {
    color: #ffffff;
    font-size: 22px;
    font-weight: 900;
}
QLabel#sidebarSection {
    color: #5f9d96;
    background: transparent;
    font-size: 9px;
    font-weight: 800;
    letter-spacing: 1.5px;
    padding: 12px 14px 4px 14px;
}
QFrame#sidebarDivider {
    background-color: #1b5550;
    border: none;
}
QFrame#sidebar QPushButton {
    background: transparent;
    border: none;
    border-radius: 12px;
    color: #ccfbf1;
    text-align: left;
    padding: 9px 14px;
    font-size: 13px;
    font-weight: 600;
}
QFrame#sidebar QPushButton:hover {
    background-color: #134e4a;
    color: #ffffff;
}
QFrame#sidebar QPushButton:checked {
    background-color: #ffffff;
    color: #115e59;
    font-weight: 700;
}
QFrame#sidebar QPushButton:disabled {
    color: #3f6e6b;
}
QLabel#userChip {
    background-color: #134e4a;
    border-radius: 12px;
    padding: 8px 10px;
    color: #e6fffb;
    font-size: 11px;
    font-weight: 600;
}
QFrame#topbar {
    background-color: #fffbf5;
    border: none;
    border-bottom: 1px solid #d5f1ec;
}
QLabel[role="h1"] {
    font-size: 25px;
    font-weight: 800;
    color: #0f2e2f;
}
QLabel[role="h2"] {
    font-size: 18px;
    font-weight: 800;
    color: #0f2e2f;
}
QLabel[role="subtitle"] {
    color: #48605f;
    font-size: 13px;
}
QLabel[role="cardTitle"] {
    font-size: 15px;
    font-weight: 800;
    color: #0f2e2f;
}
QLabel[role="cardHint"] {
    color: #48605f;
    font-size: 12px;
}
QLabel[role="kpiTitle"] {
    color: #48605f;
    font-size: 11px;
    font-weight: 700;
}
QLabel[role="kpiValue"] {
    color: #0f2e2f;
    font-size: 24px;
    font-weight: 900;
}
QLabel[role="kpiHint"] {
    color: #48605f;
    font-size: 11px;
}
QLabel[role="fieldLabel"] {
    color: #48605f;
    font-size: 11px;
    font-weight: 700;
}
QLabel[role="muted"] {
    color: #48605f;
    font-size: 12px;
}
QLabel[role="fieldError"] {
    color: #be123c;
    font-size: 11px;
    font-weight: 600;
}
QLabel[role="eyebrow"] {
    background-color: #ccfbf1;
    color: #115e59;
    border-radius: 11px;
    padding: 4px 11px;
    font-size: 11px;
    font-weight: 800;
}
QLabel[role="badge"] {
    border-radius: 10px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 800;
}
QLabel[role="badge"][tone="success"] { background-color: #d1fae5; color: #065f46; }
QLabel[role="badge"][tone="warning"] { background-color: #fef3c7; color: #92400e; }
QLabel[role="badge"][tone="danger"] { background-color: #ffe4e6; color: #be123c; }
QLabel[role="badge"][tone="info"] { background-color: #e0f2fe; color: #075985; }
QLabel[role="badge"][tone="violet"] { background-color: #ede9fe; color: #5b21b6; }
QLabel[role="badge"][tone="indigo"] { background-color: #e0e7ff; color: #3730a3; }
QLabel[role="badge"][tone="brand"] { background-color: #ccfbf1; color: #115e59; }
QLabel[role="badge"][tone="neutral"] { background-color: #e2e8f0; color: #334155; }
QLabel#notice {
    border-radius: 12px;
    padding: 10px 14px;
    font-size: 12px;
    font-weight: 700;
}
QLabel#notice[noticeTone="error"] { background-color: #fff1f2; color: #9f1239; border: 1px solid #fecdd3; }
QLabel#notice[noticeTone="success"] { background-color: #ecfdf5; color: #065f46; border: 1px solid #a7f3d0; }
QLabel#notice[noticeTone="info"] { background-color: #f0fdfa; color: #115e59; border: 1px solid #99f6e4; }
QLabel#notice[noticeTone="warning"] { background-color: #fffbeb; color: #92400e; border: 1px solid #fde68a; }
QFrame#card, QFrame#kpiCard {
    background-color: #ffffff;
    border: 1px solid #d5f1ec;
    border-radius: 18px;
}
QFrame#softPanel {
    background-color: #f6fdfc;
    border: 1px solid #d5f1ec;
    border-radius: 14px;
}
QFrame#loginCard {
    background-color: #ffffff;
    border: 1px solid #d5f1ec;
    border-radius: 24px;
}
QFrame#serverBanner {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0b3b3e, stop:0.55 #115e59, stop:1 #0f766e);
    border-radius: 20px;
    border: none;
}
QFrame#serverBanner QLabel {
    color: #ffffff;
    background: transparent;
}
QPushButton {
    background-color: #ffffff;
    border: 1px solid #b9ece4;
    border-radius: 13px;
    padding: 7px 14px;
    color: #115e59;
    font-size: 12px;
    font-weight: 700;
}
QPushButton:hover {
    background-color: #f0fdfa;
    border-color: #5eead4;
}
QPushButton:pressed {
    background-color: #ccfbf1;
}
QPushButton:disabled {
    color: #9ab3b1;
    background-color: #f7fbfa;
    border-color: #e3f4f1;
}
QPushButton[variant="primary"] {
    background-color: #0f766e;
    border: none;
    color: #ffffff;
}
QPushButton[variant="primary"]:hover { background-color: #115e59; }
QPushButton[variant="primary"]:pressed { background-color: #0b3b3e; }
QPushButton[variant="orange"] {
    background-color: #f97316;
    border: none;
    color: #ffffff;
}
QPushButton[variant="orange"]:hover { background-color: #ea580c; }
QPushButton[variant="danger"] {
    background-color: #e11d48;
    border: none;
    color: #ffffff;
}
QPushButton[variant="danger"]:hover { background-color: #be123c; }
QPushButton[variant="ghost"] {
    background-color: transparent;
    border: none;
    color: #48605f;
}
QPushButton[variant="ghost"]:hover {
    background-color: #f0fdfa;
    color: #115e59;
}
QPushButton[variant="ghostDanger"] {
    background-color: transparent;
    border: none;
    color: #be123c;
}
QPushButton[variant="ghostDanger"]:hover { background-color: #fff1f2; }
QPushButton[segment="left"] {
    border-top-right-radius: 0;
    border-bottom-right-radius: 0;
}
QPushButton[segment="right"] {
    border-top-left-radius: 0;
    border-bottom-left-radius: 0;
}
QPushButton[segment="left"]:checked, QPushButton[segment="right"]:checked {
    background-color: #0f766e;
    border-color: #0f766e;
    color: #ffffff;
}
QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox, QTextEdit, QPlainTextEdit {
    background-color: #ffffff;
    border: 1px solid #cdeee8;
    border-radius: 12px;
    padding: 7px 10px;
    color: #0f2e2f;
    font-size: 13px;
    selection-background-color: #99f6e4;
    selection-color: #0b3b3e;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #2dd4bf;
    background-color: #ffffff;
}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QTextEdit:disabled {
    background-color: #f6fbfa;
    color: #7f9a98;
}
QLineEdit[invalid="true"] {
    border: 1px solid #fb7185;
    background-color: #fff7f8;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #ffffff;
    border: 1px solid #cdeee8;
    color: #0f2e2f;
    selection-background-color: #ccfbf1;
    selection-color: #0f2e2f;
    outline: none;
}
QCheckBox {
    color: #0f2e2f;
    spacing: 7px;
    font-size: 13px;
}
QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border-radius: 5px;
    border: 1px solid #99d9cf;
    background: #ffffff;
}
QCheckBox::indicator:checked {
    background-color: #0f766e;
    border-color: #0f766e;
}
QRadioButton {
    color: #0f2e2f;
    spacing: 7px;
}
QTableWidget {
    background-color: #ffffff;
    color: #0f2e2f;
    alternate-background-color: #f8fdfc;
    border: none;
    gridline-color: transparent;
    selection-background-color: #d7fbf5;
    selection-color: #0f2e2f;
    font-size: 12px;
}
QTableWidget::item {
    color: #0f2e2f;
    padding: 6px 8px;
    border-bottom: 1px solid #eef9f7;
}
QHeaderView::section {
    background-color: #f0fdfa;
    color: #48605f;
    font-size: 11px;
    font-weight: 800;
    padding: 9px 8px;
    border: none;
    border-bottom: 1px solid #d5f1ec;
}
QTableCornerButton::section {
    background-color: #f0fdfa;
    border: none;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #c6ebe5;
    border-radius: 4px;
    min-height: 28px;
}
QScrollBar::handle:vertical:hover { background: #8fd9cf; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #c6ebe5;
    border-radius: 4px;
    min-width: 28px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QScrollArea {
    background: transparent;
    border: none;
}
QSplitter::handle {
    background: transparent;
    height: 8px;
}
QStatusBar {
    background-color: #ffffff;
    border-top: 1px solid #d5f1ec;
    color: #48605f;
    font-size: 11px;
}
QToolTip {
    background-color: #0b3b3e;
    color: #ffffff;
    border: none;
    padding: 5px 8px;
    border-radius: 6px;
}
QMenu {
    background-color: #ffffff;
    color: #0f2e2f;
    border: 1px solid #cdeee8;
    padding: 4px;
}
QMenu::item {
    padding: 6px 18px;
    border-radius: 8px;
}
QMenu::item:selected {
    background-color: #f0fdfa;
    color: #115e59;
}
QProgressBar {
    border: none;
    background-color: #e6f7f4;
    color: #0f2e2f;
    border-radius: 5px;
    height: 10px;
    text-align: center;
}
QProgressBar::chunk {
    background-color: #14b8a6;
    border-radius: 5px;
}
"""
