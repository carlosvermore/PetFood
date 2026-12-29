"""Asistente de primera ejecución: crea la tienda y el administrador inicial."""

from __future__ import annotations

from typing import Any

from petfood_api.config import Settings
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import widgets
from .bootstrap import SetupError, create_first_admin, validate_setup_fields


class SetupWizard(QDialog):
    """Diálogo modal que se muestra cuando la base aún no tiene administradores."""

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.created_admin: dict[str, Any] | None = None
        self.credentials: tuple[str, str] | None = None

        self.setWindowTitle("PetFood Hub · Configuración inicial")
        self.setModal(True)
        self.setMinimumWidth(600)
        self.setObjectName("setupDialog")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(14)

        logo = QLabel("petf🐾d")
        logo.setStyleSheet("font-size: 26px; font-weight: 900; color: #0f766e;")
        outer.addWidget(logo)

        eyebrow = QLabel("PRIMERA EJECUCIÓN")
        eyebrow.setProperty("role", "eyebrow")
        eyebrow.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        outer.addWidget(eyebrow, alignment=Qt.AlignmentFlag.AlignLeft)

        title = QLabel("Bienvenido a PetFood Hub")
        title.setProperty("role", "h1")
        outer.addWidget(title)

        intro = QLabel(
            "Vamos a preparar tu tienda. Crea la cuenta de administrador y define el nombre "
            "del negocio: este equipo alojará la API y tus clientes podrán comprar desde la web "
            "o la app Android en la misma red Wi-Fi."
        )
        intro.setProperty("role", "subtitle")
        intro.setWordWrap(True)
        outer.addWidget(intro)

        self.banner = widgets.Banner()
        outer.addWidget(self.banner)

        self.store_input = QLineEdit("PetFood")
        self.store_input.setPlaceholderText("Nombre comercial de tu tienda")
        self.store_input.setMaxLength(120)
        self.store_field = widgets.Field("Nombre de la tienda", self.store_input)
        outer.addWidget(self.store_field)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Ej.: Laura Gómez")
        self.name_input.setMaxLength(120)
        self.name_field = widgets.Field("Tu nombre (administrador)", self.name_input)
        outer.addWidget(self.name_field)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("admin@tutienda.com")
        self.email_field = widgets.Field(
            "Correo electrónico",
            self.email_input,
            "Con este correo iniciarás sesión en el escritorio y en el panel web.",
        )
        outer.addWidget(self.email_field)

        passwords = QHBoxLayout()
        passwords.setSpacing(12)
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Mínimo 8 caracteres")
        self.password_field = widgets.Field(
            "Contraseña",
            self.password_input,
            "Al menos 8 caracteres, combinando letras y números.",
        )
        self.confirm_input = QLineEdit()
        self.confirm_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_input.setPlaceholderText("Repite la contraseña")
        self.confirm_field = widgets.Field("Confirmar contraseña", self.confirm_input)
        passwords.addWidget(self.password_field, 1)
        passwords.addWidget(self.confirm_field, 1)
        outer.addLayout(passwords)

        self.seed_demo_check = QCheckBox(
            "Incluir datos de demostración (3 clientes, 1 empleado y 11 pedidos de ejemplo)"
        )
        self.seed_demo_check.setChecked(True)
        outer.addWidget(self.seed_demo_check)
        demo_hint = QLabel(
            "Los datos de ejemplo te permiten ver de inmediato el tablero, los pedidos, "
            "el inventario y los clientes. Desmarca la opción si prefieres iniciar tu tienda vacía."
        )
        demo_hint.setProperty("role", "muted")
        demo_hint.setWordWrap(True)
        outer.addWidget(demo_hint)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        hint = QLabel("Podrás cambiar estos datos más adelante en Configuración y Usuarios.")
        hint.setProperty("role", "muted")
        hint.setWordWrap(True)
        actions.addWidget(hint, 1)
        self.cancel_button = widgets.button("Salir", "ghost", on_click=self.reject)
        self.submit_button = widgets.button(
            "Crear tienda y continuar", "primary", on_click=self._submit
        )
        self.submit_button.setDefault(True)
        actions.addWidget(self.cancel_button)
        actions.addWidget(self.submit_button)
        outer.addLayout(actions)

        for line_edit in (
            self.store_input,
            self.name_input,
            self.email_input,
            self.password_input,
            self.confirm_input,
        ):
            line_edit.returnPressed.connect(self._submit)

    def _clear_errors(self) -> None:
        for field in (
            self.store_field,
            self.name_field,
            self.email_field,
            self.password_field,
            self.confirm_field,
        ):
            field.set_error(None)
        self.banner.clear()

    def _submit(self) -> None:
        self._clear_errors()
        store_name = self.store_input.text().strip()
        name = self.name_input.text().strip()
        email = self.email_input.text().strip()
        password = self.password_input.text()
        confirm = self.confirm_input.text()

        errors = validate_setup_fields(name=name, email=email, password=password, confirm=confirm)
        if len(store_name) < 2:
            errors["store_name"] = "Escribe el nombre de tu tienda (mínimo 2 caracteres)."

        if errors:
            mapping = {
                "store_name": self.store_field,
                "name": self.name_field,
                "email": self.email_field,
                "password": self.password_field,
                "confirm": self.confirm_field,
            }
            first: QWidget | None = None
            for key, field in mapping.items():
                message = errors.get(key)
                field.set_error(message)
                if message and first is None:
                    first = field.control
            self.banner.show_message("Revisa los campos marcados para continuar.", "error")
            if first is not None:
                first.setFocus()
            return

        try:
            self.created_admin = create_first_admin(
                self.settings,
                name=name,
                email=email,
                password=password,
                store_name=store_name,
            )
        except SetupError as exc:
            self.banner.show_message(str(exc), "error")
            return
        except Exception as exc:  # noqa: BLE001 - error inesperado de base de datos
            self.banner.show_message(f"No se pudo crear la tienda: {exc}", "error")
            return

        self.credentials = (email.lower(), password)
        self.accept()
