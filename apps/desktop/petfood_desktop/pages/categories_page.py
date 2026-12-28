"""Página «Categorías» y diálogo de creación/edición."""

from __future__ import annotations

import re
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from .base import BasePage

SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ICON_SUGGESTIONS = "🐶 🐱 🐠 🐦 🐹 🐰 🦴 🥫 🎾 🧼"


class CategoryDialog(QDialog):
    def __init__(
        self,
        api: DesktopApi,
        category: dict[str, Any] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.category = category
        self.saved_category: dict[str, Any] | None = None
        self.editing = category is not None

        self.setWindowTitle("Editar categoría" if self.editing else "Nueva categoría")
        self.setModal(True)
        self.setMinimumWidth(520)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(12)
        title = QLabel("Editar categoría" if self.editing else "Nueva categoría")
        title.setProperty("role", "h1")
        outer.addWidget(title)
        subtitle = QLabel(
            "Organiza el catálogo por tipo de mascota o necesidad. El orden define cómo aparecen "
            "las categorías en la tienda."
        )
        subtitle.setProperty("role", "subtitle")
        subtitle.setWordWrap(True)
        outer.addWidget(subtitle)

        self.banner = widgets.Banner()
        outer.addWidget(self.banner)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Ej.: Perros")
        self.name_input.setMaxLength(80)
        self.name_field = widgets.Field("Nombre", self.name_input)

        self.icon_input = QLineEdit()
        self.icon_input.setPlaceholderText("🐶")
        self.icon_input.setMaxLength(8)
        self.icon_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_field = widgets.Field(
            "Ícono (emoji)", self.icon_input, f"Sugerencias: {ICON_SUGGESTIONS}"
        )

        self.slug_input = QLineEdit()
        self.slug_input.setPlaceholderText("Se genera automáticamente desde el nombre")
        self.slug_input.setMaxLength(100)
        self.slug_field = widgets.Field(
            "Slug (opcional)", self.slug_input, "Solo minúsculas, números y guiones."
        )

        self.order_spin = QSpinBox()
        self.order_spin.setRange(0, 9999)
        self.order_field = widgets.Field("Orden", self.order_spin)

        self.description_edit = QTextEdit()
        self.description_edit.setFixedHeight(72)
        self.description_edit.setPlaceholderText("Describe qué productos encontrarán aquí…")
        self.description_field = widgets.Field("Descripción (opcional)", self.description_edit)

        grid.addWidget(self.name_field, 0, 0)
        grid.addWidget(self.icon_field, 0, 1)
        grid.addWidget(self.slug_field, 1, 0, 1, 2)
        grid.addWidget(self.order_field, 2, 0)
        grid.addWidget(self.description_field, 3, 0, 1, 2)
        grid.setColumnStretch(0, 2)
        grid.setColumnStretch(1, 1)
        outer.addLayout(grid)

        self.active_check = QCheckBox("Categoría activa (visible en la tienda)")
        self.active_check.setChecked(True)
        outer.addWidget(self.active_check)

        footer = QHBoxLayout()
        footer.addStretch(1)
        self.cancel_button = widgets.button("Cancelar", "ghost", on_click=self.reject)
        self.save_button = widgets.button(
            "Guardar cambios" if self.editing else "Crear categoría", "primary", on_click=self._save
        )
        self.save_button.setDefault(True)
        footer.addWidget(self.cancel_button)
        footer.addWidget(self.save_button)
        outer.addLayout(footer)

        if category:
            self.name_input.setText(str(category.get("name", "")))
            self.icon_input.setText(str(category.get("icon") or ""))
            self.slug_input.setText(str(category.get("slug", "")))
            self.order_spin.setValue(int(category.get("sort_order", 0)))
            self.description_edit.setPlainText(str(category.get("description") or ""))
            self.active_check.setChecked(bool(category.get("is_active", True)))

    def _clear_errors(self) -> None:
        for field in (
            self.name_field,
            self.icon_field,
            self.slug_field,
            self.order_field,
            self.description_field,
        ):
            field.set_error(None)
        self.banner.clear()

    def _save(self) -> None:
        self._clear_errors()
        name = self.name_input.text().strip()
        icon = self.icon_input.text().strip()
        slug = self.slug_input.text().strip().lower()
        description = self.description_edit.toPlainText().strip()
        errors: dict[str, str] = {}
        if len(name) < 2:
            errors["name"] = "El nombre debe tener al menos 2 caracteres."
        if len(icon) > 16:
            errors["icon"] = "Usa un solo emoji o texto corto (máximo 16 caracteres)."
        if slug and not SLUG_PATTERN.match(slug):
            errors["slug"] = "El slug solo admite minúsculas, números y guiones."
        if len(description) > 300:
            errors["description"] = "La descripción no puede superar 300 caracteres."
        mapping = {
            "name": self.name_field,
            "icon": self.icon_field,
            "slug": self.slug_field,
            "description": self.description_field,
        }
        if errors:
            for key, message in errors.items():
                mapping[key].set_error(message)
            self.banner.show_message("Revisa los campos marcados para continuar.", "error")
            return

        payload = {
            "name": name,
            "icon": icon or None,
            "slug": slug or None,
            "description": description or None,
            "sort_order": int(self.order_spin.value()),
            "is_active": self.active_check.isChecked(),
        }
        try:
            if self.category is not None:
                saved = self.api.patch(f"/admin/categories/{self.category['id']}", payload)
            else:
                saved = self.api.post("/admin/categories", payload)
        except ApiClientError as exc:
            for key, field in mapping.items():
                if key in exc.field_errors:
                    field.set_error(exc.field_errors[key])
            self.banner.show_message(exc.message, "error")
            return
        self.saved_category = saved
        self.accept()


class CategoriesPage(BasePage):
    def __init__(self, api: DesktopApi, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.api = api
        self.categories: list[dict[str, Any]] = []
        self._build_ui()

    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Categorías",
            "Organiza el catálogo por tipo de mascota o necesidad. Las categorías inactivas se "
            "ocultan de la tienda.",
        )
        self.new_button = widgets.button("Nueva categoría", "primary", on_click=self._new_category)
        header.add_action(self.new_button)
        self.body.addWidget(header)

        self.banner = widgets.Banner()
        self.body.addWidget(self.banner)

        table_card = widgets.Card()
        table_card.body.setContentsMargins(6, 6, 6, 6)
        self.table = widgets.DataTable(
            ["Orden", "Categoría", "Slug", "Descripción", "Productos", "Estado"], stretch_column=3
        )
        self.table.setMinimumHeight(300)
        self.table.cellDoubleClicked.connect(lambda *_: self._edit_selected())
        table_card.body.addWidget(self.table)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.edit_button = widgets.button("Editar seleccionada", on_click=self._edit_selected)
        self.toggle_button = widgets.button("Ocultar / activar", on_click=self._toggle_selected)
        self.delete_button = widgets.button(
            "Eliminar", "ghostDanger", on_click=self._delete_selected
        )
        self.count_label = QLabel("")
        self.count_label.setProperty("role", "muted")
        footer.addWidget(self.edit_button)
        footer.addWidget(self.toggle_button)
        footer.addWidget(self.delete_button)
        footer.addStretch(1)
        footer.addWidget(self.count_label)
        table_card.body.addLayout(footer)
        self.body.addWidget(table_card)
        self.body.addStretch(1)

    def refresh(self) -> None:
        self.banner.clear()
        self._reload_data()

    def _reload_data(self) -> bool:
        try:
            categories = self.api.get("/admin/categories")
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return False
            self.banner.show_message(exc.message, "error")
            return False
        self.categories = list(categories)
        rows: list[list[Any]] = []
        for category in self.categories:
            default_icon = "🐾"
            rows.append(
                [
                    str(category.get("sort_order", 0)),
                    f"{category.get('icon') or default_icon} {category.get('name', '')}",
                    category.get("slug", ""),
                    category.get("description") or "—",
                    str(category.get("product_count", 0)),
                    widgets.BadgeSpec(
                        "Activa" if category.get("is_active", True) else "Inactiva",
                        "success" if category.get("is_active", True) else "neutral",
                    ),
                ]
            )
        self.table.set_rows(rows, data=self.categories)
        count = len(self.categories)
        self.count_label.setText(f"{count} {'categoría' if count == 1 else 'categorías'}")
        return True

    def _selected_category(self) -> dict[str, Any] | None:
        category = self.table.selected_data()
        return category if isinstance(category, dict) else None

    def _new_category(self) -> None:
        next_order = max((int(c.get("sort_order", 0)) for c in self.categories), default=-1) + 1
        dialog = CategoryDialog(self.api, None, self)
        dialog.order_spin.setValue(next_order)
        dialog.exec()
        if dialog.saved_category:
            self.banner.show_message("Categoría creada correctamente.", "success")
            self._reload_data()

    def _edit_selected(self) -> None:
        category = self._selected_category()
        if category is None:
            self.banner.show_message("Selecciona una categoría para editarla.", "info")
            return
        dialog = CategoryDialog(self.api, category, self)
        dialog.exec()
        if dialog.saved_category:
            self.banner.show_message("Categoría actualizada correctamente.", "success")
            self._reload_data()

    def _toggle_selected(self) -> None:
        category = self._selected_category()
        if category is None:
            self.banner.show_message("Selecciona una categoría para activarla u ocultarla.", "info")
            return
        new_state = not bool(category.get("is_active", True))
        try:
            self.api.patch(f"/admin/categories/{category['id']}", {"is_active": new_state})
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.banner.show_message(
            "Categoría activada." if new_state else "Categoría ocultada de la tienda.", "success"
        )
        self._reload_data()

    def _delete_selected(self) -> None:
        category = self._selected_category()
        if category is None:
            self.banner.show_message("Selecciona una categoría para eliminarla.", "info")
            return
        confirmed = widgets.confirm(
            self,
            "Eliminar categoría",
            f"¿Eliminar la categoría «{category.get('name', '')}»? "
            "Esta acción no se puede deshacer.",
            "Eliminar categoría",
            destructive=True,
        )
        if not confirmed:
            return
        try:
            self.api.delete(f"/admin/categories/{category['id']}")
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.banner.show_message("Categoría eliminada correctamente.", "success")
        self._reload_data()
