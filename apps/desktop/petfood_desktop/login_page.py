"""Página de inicio de sesión para el personal (ADMIN y STAFF)."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from . import widgets
from .api_client import ApiClientError, DesktopApi


class LoginPage(QWidget):
    """Formulario de acceso; emite `logged_in` con el usuario autenticado."""

    logged_in = Signal(dict)

    def __init__(self, api: DesktopApi, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.api = api
        self.setObjectName("pageRoot")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.addStretch(1)

        card = QFrame()
        card.setObjectName("loginCard")
        card.setMaximumWidth(440)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 28, 30, 28)
        card_layout.setSpacing(12)

        logo = QLabel("petf🐾d")
        logo.setStyleSheet("font-size: 24px; font-weight: 900; color: #0f766e;")
        card_layout.addWidget(logo)

        eyebrow = QLabel("PANEL ADMINISTRATIVO")
        eyebrow.setProperty("role", "eyebrow")
        card_layout.addWidget(eyebrow, alignment=Qt.AlignmentFlag.AlignLeft)

        title = QLabel("Inicia sesión")
        title.setProperty("role", "h1")
        card_layout.addWidget(title)

        subtitle = QLabel(
            "Accede con tu cuenta de administrador o empleado para gestionar pedidos, "
            "productos e inventario de la tienda."
        )
        subtitle.setProperty("role", "subtitle")
        subtitle.setWordWrap(True)
        card_layout.addWidget(subtitle)

        self.banner = widgets.Banner()
        card_layout.addWidget(self.banner)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("tu@correo.com")
        self.email_field = widgets.Field("Correo electrónico", self.email_input)
        card_layout.addWidget(self.email_field)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Tu contraseña")
        self.password_field = widgets.Field("Contraseña", self.password_input)
        card_layout.addWidget(self.password_field)

        self.login_button = widgets.button("Ingresar al panel", "primary", on_click=self._submit)
        self.login_button.setMinimumHeight(40)
        self.login_button.setDefault(True)
        card_layout.addWidget(self.login_button)

        hint = QLabel(
            "Durante la primera ejecución creaste una cuenta de administrador; usa esas "
            "credenciales. Si aún no tienes cuenta, pide a un administrador que te invite."
        )
        hint.setProperty("role", "muted")
        hint.setWordWrap(True)
        card_layout.addWidget(hint)

        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(card)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(2)

        self.email_input.returnPressed.connect(self._submit)
        self.password_input.returnPressed.connect(self._submit)

    def prefill(self, email: str) -> None:
        self.email_input.setText(email)
        self.password_input.clear()
        self.password_input.setFocus()

    def _submit(self) -> None:
        self.email_field.set_error(None)
        self.password_field.set_error(None)
        self.banner.clear()
        email = self.email_input.text().strip()
        password = self.password_input.text()
        if not email:
            self.email_field.set_error("Ingresa tu correo electrónico.")
        if not password:
            self.password_field.set_error("Ingresa tu contraseña.")
        if not email or not password:
            self.banner.show_message("Completa correo y contraseña para ingresar.", "error")
            return

        self.login_button.setEnabled(False)
        try:
            user: dict[str, Any] = self.api.login(email, password)
        except ApiClientError as exc:
            if exc.status == 429:
                self.banner.show_message(
                    "Demasiados intentos fallidos. Espera unos minutos antes de volver a intentar.",
                    "warning",
                )
            elif exc.status == 0:
                self.banner.show_message(exc.message, "error")
            else:
                self.banner.show_message(exc.message, "error")
                self.password_input.clear()
                self.password_input.setFocus()
            return
        finally:
            self.login_button.setEnabled(True)
        self.password_input.clear()
        self.logged_in.emit(user)
