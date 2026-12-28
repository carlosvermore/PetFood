"""Base común de las páginas: contenedor con desplazamiento vertical y manejo de sesión."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget

from ..api_client import ApiClientError


class BasePage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("pageRoot")
        self.api: Any = None
        self.auth_lost: Callable[[], None] | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.content = QWidget()
        self.content.setObjectName("contentArea")
        self.body = QVBoxLayout(self.content)
        self.body.setContentsMargins(26, 22, 26, 26)
        self.body.setSpacing(16)
        self.scroll.setWidget(self.content)
        outer.addWidget(self.scroll)

    def refresh(self) -> None:
        """Recarga los datos de la página; las subclases lo implementan."""

    def check_auth_error(self, exc: ApiClientError) -> bool:
        """Si la sesión ya no es válida avisa a la ventana principal; True si ya se manejó."""
        if exc.status == 401 and not getattr(self.api, "is_authenticated", True):
            if self.api is not None:
                self.api.clear_session()
            if self.auth_lost is not None:
                self.auth_lost()
            return True
        return False
