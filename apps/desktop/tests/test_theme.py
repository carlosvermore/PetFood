"""Pruebas de la paleta y el tema visual de la aplicación de escritorio."""

from __future__ import annotations

from petfood_desktop.theme import apply_theme, build_palette
from petfood_desktop.widgets import BadgeSpec, DataTable
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


def test_app_palette_keeps_dark_text_over_light_backgrounds():
    palette = build_palette()
    assert palette.color(QPalette.ColorRole.Window).name() == "#fffbf5"
    assert palette.color(QPalette.ColorRole.WindowText).name() == "#0f2e2f"
    assert palette.color(QPalette.ColorRole.Base).name() == "#ffffff"
    assert palette.color(QPalette.ColorRole.Text).name() == "#0f2e2f"
    assert palette.color(QPalette.ColorRole.HighlightedText).name() == "#0b3b3e"
    assert palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text).name() == "#7f9a98"


def test_table_text_is_visible_after_applying_theme_over_dark_system_palette(qtbot):
    """Regresión: con Windows en modo oscuro el texto de las tablas debe verse sin seleccionar."""
    app = QApplication.instance()
    assert app is not None
    previous_palette = QPalette(app.palette())
    previous_stylesheet = app.styleSheet()
    try:
        # Simula la paleta oscura que Qt recibe cuando Windows está en modo oscuro.
        dark_palette = QPalette()
        dark_palette.setColor(QPalette.ColorRole.WindowText, QColor("#ffffff"))
        dark_palette.setColor(QPalette.ColorRole.Text, QColor("#ffffff"))
        dark_palette.setColor(QPalette.ColorRole.Base, QColor("#2d2d2d"))
        dark_palette.setColor(QPalette.ColorRole.Window, QColor("#1e1e1e"))
        app.setPalette(dark_palette)
        app.setStyleSheet("")

        apply_theme(app)
        assert app.palette().color(QPalette.ColorRole.Text).name() == "#0f2e2f"

        table = DataTable(["Producto", "Unidades", "Estado"])
        table.set_rows(
            [
                ["Paté de Pavo para Gato 85 g", "4", BadgeSpec("Listo", "success")],
                ["Otro producto", "7", BadgeSpec("Pendiente", "warning")],
            ]
        )
        table.resize(560, 220)
        qtbot.addWidget(table)
        table.show()
        qtbot.wait(50)

        assert table.palette().color(QPalette.ColorRole.Text).name() == "#0f2e2f"
        rect = table.visualItemRect(table.item(0, 0))
        image = table.viewport().grab().toImage()
        dark_pixels = 0
        for y in range(max(0, rect.top()), min(image.height(), rect.bottom() + 1)):
            for x in range(max(0, rect.left()), min(image.width(), rect.right() + 1)):
                if image.pixelColor(x, y).lightness() < 130:
                    dark_pixels += 1
        assert dark_pixels > 50
    finally:
        app.setStyleSheet(previous_stylesheet)
        app.setPalette(previous_palette)
