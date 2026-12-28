"""Página «Usuarios» (solo administradores) y diálogo de cuentas internas."""

from __future__ import annotations

import re
from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from .. import widgets
from ..api_client import ApiClientError, DesktopApi
from ..formatting import ROLE_LABELS, format_datetime
from .base import BasePage

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ROLE_TONES = {"ADMIN": "brand", "STAFF": "info", "CUSTOMER": "neutral"}


def password_error(password: str) -> str | None:
    if len(password) < 8:
        return "La contraseña debe tener al menos 8 caracteres."
    if len(password) > 128:
        return "La contraseña no puede superar 128 caracteres."
    if not any(char.isdigit() for char in password) or not any(char.isalpha() for char in password):
        return "La contraseña debe combinar letras y números."
    return None


class UserDialog(QDialog):
    def __init__(
        self,
        api: DesktopApi,
        user: dict[str, Any] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.user = user
        self.editing = user is not None
        self.saved_user: dict[str, Any] | None = None

        self.setWindowTitle("Editar usuario" if self.editing else "Nuevo usuario")
        self.setModal(True)
        self.setMinimumWidth(500)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(12)
        title = QLabel("Editar usuario" if self.editing else "Nuevo usuario")
        title.setProperty("role", "h1")
        outer.addWidget(title)
        subtitle = QLabel(
            "Los empleados gestionan pedidos, catálogo e inventario. Los administradores además "
            "configuran la tienda, los usuarios y consultan la auditoría."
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
        self.name_input.setMaxLength(120)
        self.name_field = widgets.Field("Nombre completo", self.name_input)

        self.email_input = QLineEdit()
        self.email_input.setMaxLength(254)
        self.email_input.setEnabled(not self.editing)
        self.email_field = widgets.Field(
            "Correo electrónico",
            self.email_input,
            "El correo no se puede cambiar una vez creada la cuenta." if self.editing else None,
        )

        self.phone_input = QLineEdit()
        self.phone_input.setMaxLength(30)
        self.phone_field = widgets.Field("Teléfono (opcional)", self.phone_input)

        self.role_combo = QComboBox()
        for value in ("STAFF", "ADMIN", "CUSTOMER"):
            self.role_combo.addItem(ROLE_LABELS[value], value)
        self.role_field = widgets.Field("Rol", self.role_combo)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMaxLength(128)
        self.password_field = widgets.Field(
            "Nueva contraseña (opcional)" if self.editing else "Contraseña temporal",
            self.password_input,
            "Déjala vacía para conservar la contraseña actual."
            if self.editing
            else "Mínimo 8 caracteres, combinando letras y números.",
        )

        self.active_check = QCheckBox("Cuenta activa (al desactivarla se cierran sus sesiones)")
        self.active_check.setChecked(True)
        if not self.editing:
            self.active_check.hide()

        grid.addWidget(self.name_field, 0, 0)
        grid.addWidget(self.email_field, 0, 1)
        grid.addWidget(self.phone_field, 1, 0)
        grid.addWidget(self.role_field, 1, 1)
        grid.addWidget(self.password_field, 2, 0, 1, 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        outer.addLayout(grid)
        outer.addWidget(self.active_check)

        footer = QHBoxLayout()
        footer.addStretch(1)
        self.cancel_button = widgets.button("Cancelar", "ghost", on_click=self.reject)
        self.save_button = widgets.button(
            "Guardar cambios" if self.editing else "Crear usuario", "primary", on_click=self._save
        )
        self.save_button.setDefault(True)
        footer.addWidget(self.cancel_button)
        footer.addWidget(self.save_button)
        outer.addLayout(footer)

        if user:
            self.name_input.setText(str(user.get("name", "")))
            self.email_input.setText(str(user.get("email", "")))
            self.phone_input.setText(str(user.get("phone") or ""))
            index = self.role_combo.findData(user.get("role"))
            if index >= 0:
                self.role_combo.setCurrentIndex(index)
            self.active_check.setChecked(bool(user.get("is_active", True)))

    def _clear_errors(self) -> None:
        for field in (
            self.name_field,
            self.email_field,
            self.phone_field,
            self.role_field,
            self.password_field,
        ):
            field.set_error(None)
        self.banner.clear()

    def _save(self) -> None:
        self._clear_errors()
        name = self.name_input.text().strip()
        email = self.email_input.text().strip()
        phone = self.phone_input.text().strip()
        role = self.role_combo.currentData()
        password = self.password_input.text()

        errors: dict[str, str] = {}
        if len(name) < 2:
            errors["name"] = "El nombre debe tener al menos 2 caracteres."
        if not self.editing and not EMAIL_PATTERN.match(email):
            errors["email"] = "Ingresa un correo electrónico válido."
        if not self.editing:
            message = password_error(password)
            if message:
                errors["password"] = message
        elif password:
            message = password_error(password)
            if message:
                errors["new_password"] = message

        mapping = {
            "name": self.name_field,
            "email": self.email_field,
            "phone": self.phone_field,
            "role": self.role_field,
            "password": self.password_field,
            "new_password": self.password_field,
        }
        if errors:
            for key, message in errors.items():
                mapping[key].set_error(message)
            self.banner.show_message("Revisa los campos marcados para continuar.", "error")
            return

        try:
            if self.editing and self.user is not None:
                payload: dict[str, Any] = {
                    "name": name,
                    "phone": phone or None,
                    "role": role,
                    "is_active": self.active_check.isChecked(),
                }
                if password:
                    payload["new_password"] = password
                saved = self.api.patch(f"/admin/users/{self.user['id']}", payload)
            else:
                saved = self.api.post(
                    "/admin/users",
                    {
                        "name": name,
                        "email": email,
                        "phone": phone or None,
                        "role": role,
                        "password": password,
                    },
                )
        except ApiClientError as exc:
            for key, field in mapping.items():
                if key in exc.field_errors:
                    field.set_error(exc.field_errors[key])
            self.banner.show_message(exc.message, "error")
            return
        self.saved_user = saved
        self.accept()


class UsersPage(BasePage):
    def __init__(self, api: DesktopApi, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.api = api
        self.users: list[dict[str, Any]] = []
        self._query = ""
        self._build_ui()

    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Usuarios y roles",
            "Gestiona quién puede acceder al panel y qué permisos tiene dentro de la tienda.",
        )
        self.new_button = widgets.button("Nuevo usuario", "primary", on_click=self._new_user)
        self.refresh_button = widgets.button("Actualizar", on_click=self.refresh)
        header.add_action(self.refresh_button)
        header.add_action(self.new_button)
        self.body.addWidget(header)

        self.banner = widgets.Banner()
        self.body.addWidget(self.banner)

        filters = widgets.Card()
        filters.body.setContentsMargins(16, 12, 16, 12)
        filters.body.setSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.role_combo = QComboBox()
        self.role_combo.addItem("Todos los roles", None)
        for value in ("ADMIN", "STAFF", "CUSTOMER"):
            self.role_combo.addItem(ROLE_LABELS[value], value)
        self.role_combo.currentIndexChanged.connect(self._reload)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre o correo…")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.returnPressed.connect(self._apply_search)
        self.search_button = widgets.button("Buscar", "primary", on_click=self._apply_search)
        self.clear_button = widgets.button("Limpiar", "ghost", on_click=self._clear_search)
        row.addWidget(self.role_combo)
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
            ["Nombre", "Correo", "Rol", "Estado", "Último ingreso", "Registro"], stretch_column=0
        )
        self.table.setMinimumHeight(320)
        self.table.cellDoubleClicked.connect(lambda *_: self._edit_selected())
        table_card.body.addWidget(self.table)
        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.edit_button = widgets.button("Editar usuario", on_click=self._edit_selected)
        footer.addWidget(self.edit_button)
        footer.addStretch(1)
        table_card.body.addLayout(footer)
        self.body.addWidget(table_card)
        self.body.addStretch(1)

    def _apply_search(self) -> None:
        self._query = self.search_input.text().strip()
        self._reload()

    def _clear_search(self) -> None:
        self.search_input.clear()
        self._query = ""
        self.role_combo.blockSignals(True)
        self.role_combo.setCurrentIndex(0)
        self.role_combo.blockSignals(False)
        self._reload()

    def refresh(self) -> None:
        self.banner.clear()
        self._reload()

    def _reload(self) -> None:
        role = self.role_combo.currentData() or None
        try:
            users = self.api.get("/admin/users", {"role": role, "q": self._query or None})
        except ApiClientError as exc:
            if self.check_auth_error(exc):
                return
            self.banner.show_message(exc.message, "error")
            return
        self.users = list(users)
        rows: list[list[Any]] = []
        for user in self.users:
            role_value = str(user.get("role", ""))
            rows.append(
                [
                    user.get("name", ""),
                    user.get("email", ""),
                    widgets.BadgeSpec(
                        ROLE_LABELS.get(role_value, role_value),
                        ROLE_TONES.get(role_value, "neutral"),
                    ),
                    widgets.BadgeSpec(
                        "Activo" if user.get("is_active", True) else "Inactivo",
                        "success" if user.get("is_active", True) else "danger",
                    ),
                    format_datetime(user.get("last_login_at")),
                    format_datetime(user.get("created_at"), with_time=False),
                ]
            )
        self.table.set_rows(rows, data=self.users)
        count = len(self.users)
        self.count_label.setText(f"{count} {'usuario' if count == 1 else 'usuarios'}")

    def _new_user(self) -> None:
        dialog = UserDialog(self.api, None, self)
        dialog.exec()
        if dialog.saved_user:
            self.banner.show_message("Usuario creado correctamente.", "success")
            self._reload()

    def _edit_selected(self) -> None:
        user = self.table.selected_data()
        if not isinstance(user, dict):
            self.banner.show_message("Selecciona un usuario de la tabla para editarlo.", "info")
            return
        dialog = UserDialog(self.api, user, self)
        dialog.exec()
        if dialog.saved_user:
            self.banner.show_message(
                "Usuario actualizado correctamente. Si cambió la contraseña o se desactivó, "
                "sus sesiones activas fueron revocadas.",
                "success",
            )
            self._reload()
        elif dialog.banner.text():
            self.banner.show_message(dialog.banner.text(), "warning")
