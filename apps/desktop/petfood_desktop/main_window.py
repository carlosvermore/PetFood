"""Ventana principal de PetFood Hub: navegación, sesión y páginas administrativas."""

from __future__ import annotations

import contextlib
from typing import Any

from petfood_api.config import Settings
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from . import widgets
from .api_client import ApiClientError, DesktopApi
from .formatting import ROLE_LABELS, CurrencyFormatter
from .login_page import LoginPage
from .pages.audit_page import AuditPage
from .pages.categories_page import CategoriesPage
from .pages.customers_page import CustomersPage
from .pages.dashboard_page import DashboardPage
from .pages.inventory_page import InventoryPage
from .pages.orders_page import OrdersPage
from .pages.products_page import ProductsPage
from .pages.reports_page import ReportsPage
from .pages.server_page import ServerPage
from .pages.settings_page import SettingsPage
from .pages.users_page import UsersPage
from .server import ApiServer

APP_TITLE = "PetFood Hub · Administración de tu tienda"

# (clave, título, solo administradores, requiere sesión)
PAGE_META: dict[str, tuple[str, bool, bool]] = {
    "server": ("Servidor local", False, False),
    "dashboard": ("Tablero", False, True),
    "orders": ("Pedidos", False, True),
    "inventory": ("Inventario", False, True),
    "customers": ("Clientes", False, True),
    "products": ("Productos", False, True),
    "categories": ("Categorías", False, True),
    "users": ("Usuarios", True, True),
    "reports": ("Reportes", False, True),
    "settings": ("Configuración", True, True),
    "audit": ("Auditoría", True, True),
}

NAV_SECTIONS: list[tuple[str, list[tuple[str, str]]]] = [
    (
        "OPERACIÓN",
        [
            ("server", "Servidor"),
            ("dashboard", "Tablero"),
            ("orders", "Pedidos"),
            ("inventory", "Inventario"),
            ("customers", "Clientes"),
        ],
    ),
    ("CATÁLOGO", [("products", "Productos"), ("categories", "Categorías")]),
    (
        "ADMINISTRACIÓN",
        [
            ("users", "Usuarios"),
            ("reports", "Reportes"),
            ("settings", "Configuración"),
            ("audit", "Auditoría"),
        ],
    ),
]


class MainWindow(QMainWindow):
    def __init__(
        self,
        settings: Settings,
        server: ApiServer,
        *,
        auto_start: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.server = server
        self.api = DesktopApi(server.local_base)
        self.currency = CurrencyFormatter()
        self.pages: dict[str, QWidget] = {}
        self.nav_buttons: dict[str, QPushButton] = {}
        self.nav_section_labels: dict[str, QLabel] = {}
        self._loaded: set[str] = set()
        self._pending_page: str | None = None
        self.current_key: str | None = None

        self.setWindowTitle(APP_TITLE)
        self.resize(1320, 860)
        self.setMinimumSize(1100, 720)

        self._build_ui()
        self._build_pages()
        self._apply_auth_state()
        self._show_login_page()

        self._status_timer = QTimer(self)
        self._status_timer.setInterval(3000)
        self._status_timer.timeout.connect(self._update_server_indicators)
        self._status_timer.start()

        if auto_start:
            self.start_server()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.setCentralWidget(central)

        # --- Barra lateral --------------------------------------------
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(226)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(0)

        logo_wrap = QWidget()
        logo_layout = QVBoxLayout(logo_wrap)
        logo_layout.setContentsMargins(18, 18, 18, 10)
        logo_layout.setSpacing(2)
        logo = QLabel(
            '<span style="color:#ffffff;">petf</span>'
            '<span style="color:#fb923c;">🐾</span>'
            '<span style="color:#99f6e4;">d</span>'
        )
        logo.setObjectName("sidebarLogo")
        logo.setTextFormat(Qt.TextFormat.RichText)
        logo_layout.addWidget(logo)
        tagline = QLabel("Administración · v1.0.0")
        tagline.setStyleSheet("color: #7fbdb6; font-size: 11px; font-weight: 600;")
        logo_layout.addWidget(tagline)
        side_layout.addWidget(logo_wrap)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        nav_wrap = QWidget()
        nav_layout = QVBoxLayout(nav_wrap)
        nav_layout.setContentsMargins(10, 4, 10, 8)
        nav_layout.setSpacing(3)
        for section_index, (section_title, entries) in enumerate(NAV_SECTIONS):
            if section_index > 0:
                nav_layout.addSpacing(8)
                divider = QFrame()
                divider.setObjectName("sidebarDivider")
                divider.setFixedHeight(1)
                divider.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
                nav_layout.addWidget(divider)
                nav_layout.addSpacing(2)
            caption = QLabel(section_title)
            caption.setObjectName("sidebarSection")
            caption.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            caption.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            self.nav_section_labels[section_title] = caption
            nav_layout.addWidget(caption)
            for key, label in entries:
                button = QPushButton(label)
                button.setCheckable(True)
                button.setCursor(Qt.CursorShape.PointingHandCursor)
                button.clicked.connect(lambda _checked=False, k=key: self._navigate(k))
                self.nav_group.addButton(button)
                self.nav_buttons[key] = button
                nav_layout.addWidget(button)
        nav_layout.addStretch(1)
        side_layout.addWidget(nav_wrap, 1)

        bottom = QWidget()
        bottom_layout = QVBoxLayout(bottom)
        bottom_layout.setContentsMargins(10, 8, 10, 12)
        bottom_layout.setSpacing(6)
        self.user_chip = QLabel("Sin sesión iniciada")
        self.user_chip.setObjectName("userChip")
        self.user_chip.setWordWrap(True)
        bottom_layout.addWidget(self.user_chip)
        self.logout_button = widgets.button("Cerrar sesión", on_click=self.logout)
        self.logout_button.setStyleSheet(
            "QPushButton { background: transparent; border: 1px solid #134e4a; color: #ccfbf1; }"
            "QPushButton:hover { background: #134e4a; color: #ffffff; }"
        )
        bottom_layout.addWidget(self.logout_button)
        side_layout.addWidget(bottom)
        root.addWidget(sidebar)

        # --- Contenido -------------------------------------------------
        content_col = QWidget()
        content_col.setObjectName("contentArea")
        content_layout = QVBoxLayout(content_col)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("topbar")
        topbar.setFixedHeight(56)
        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(24, 0, 24, 0)
        top_layout.setSpacing(10)
        self.topbar_title = QLabel("Iniciar sesión")
        self.topbar_title.setProperty("role", "h2")
        top_layout.addWidget(self.topbar_title)
        top_layout.addStretch(1)
        self.server_chip = widgets.badge_label("Servidor detenido", "danger")
        top_layout.addWidget(self.server_chip)
        self.open_web_button = widgets.button("Abrir web", on_click=self._open_web_store)
        top_layout.addWidget(self.open_web_button)
        self.login_top_button = widgets.button(
            "Iniciar sesión", "primary", on_click=self._prompt_login
        )
        top_layout.addWidget(self.login_top_button)
        content_layout.addWidget(topbar)

        self.stack = QStackedWidget()
        content_layout.addWidget(self.stack, 1)
        root.addWidget(content_col, 1)

        status_bar = QStatusBar()
        self.setStatusBar(status_bar)
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #48655f; font-size: 11px; padding-right: 8px;")
        status_bar.addPermanentWidget(self.status_label, 1)

    def _build_pages(self) -> None:
        self.login_page = LoginPage(self.api)
        self.login_page.logged_in.connect(self._handle_logged_in)
        self.pages["login"] = self.login_page
        self.stack.addWidget(self.login_page)

        self.server_page = ServerPage(
            self.settings,
            self.server,
            on_restored=self._handle_database_restored,
            on_status_changed=self._handle_server_status_changed,
        )
        self.pages["server"] = self.server_page

        self.dashboard_page = DashboardPage(self.api, self.currency)
        self.orders_page = OrdersPage(self.api, self.currency)
        self.products_page = ProductsPage(self.api, self.currency)
        self.categories_page = CategoriesPage(self.api)
        self.inventory_page = InventoryPage(self.api)
        self.customers_page = CustomersPage(self.api, self.currency)
        self.users_page = UsersPage(self.api)
        self.reports_page = ReportsPage(self.api)
        self.settings_page = SettingsPage(self.api, self.currency)
        self.settings_page.settings_saved.connect(self._handle_settings_saved)
        self.audit_page = AuditPage(self.api, self.currency)

        self.pages.update(
            {
                "dashboard": self.dashboard_page,
                "orders": self.orders_page,
                "products": self.products_page,
                "categories": self.categories_page,
                "inventory": self.inventory_page,
                "customers": self.customers_page,
                "users": self.users_page,
                "reports": self.reports_page,
                "settings": self.settings_page,
                "audit": self.audit_page,
            }
        )
        for key in PAGE_META:
            page = self.pages[key]
            page.api = self.api  # type: ignore[attr-defined]
            page.auth_lost = self._handle_auth_lost  # type: ignore[attr-defined]
            self.stack.addWidget(page)

    # ------------------------------------------------------------- sesión
    def _show_login_page(self, message: str | None = None, tone: str = "info") -> None:
        self.current_key = "login"
        self.stack.setCurrentWidget(self.login_page)
        self.topbar_title.setText("Iniciar sesión")
        self.nav_group.setExclusive(False)
        for button in self.nav_buttons.values():
            button.setChecked(False)
        self.nav_group.setExclusive(True)
        if message:
            self.login_page.banner.show_message(message, tone)

    def _prompt_login(self) -> None:
        self.login_page.banner.clear()
        self.login_page.email_input.setFocus()

    def _apply_auth_state(self) -> None:
        authenticated = self.api.is_authenticated
        is_admin = self.api.is_admin
        if authenticated and self.api.user:
            name = str(self.api.user.get("name", ""))
            role = ROLE_LABELS.get(str(self.api.user.get("role", "")), "")
            email = str(self.api.user.get("email", ""))
            self.user_chip.setText(f"{name}\n{role} · {email}")
            self.logout_button.setVisible(True)
            self.login_top_button.setVisible(False)
        else:
            self.user_chip.setText("Sin sesión iniciada")
            self.logout_button.setVisible(False)
            self.login_top_button.setVisible(True)
        for key, button in self.nav_buttons.items():
            _, admin_only, _ = PAGE_META[key]
            button.setVisible(not admin_only or (authenticated and is_admin))
        self._update_server_indicators()

    def _handle_logged_in(self, user: dict[str, Any]) -> None:
        self.currency.load(self.api)
        self.login_page.banner.clear()
        self.login_page.password_input.clear()
        self._apply_auth_state()
        self._loaded.clear()
        self.statusBar().showMessage(f"Sesión iniciada como {user.get('name', '')}.", 5000)
        target = self._pending_page or "dashboard"
        self._pending_page = None
        meta = PAGE_META.get(target)
        if target == "server" or meta is None or (meta[1] and not self.api.is_admin):
            target = "dashboard"
        self._navigate(target, force_refresh=True)

    def login_with(self, email: str, password: str) -> bool:
        """Inicia sesión programáticamente (usado tras el asistente inicial y en pruebas)."""
        try:
            user = self.api.login(email, password)
        except ApiClientError as exc:
            self._show_login_page()
            self.login_page.banner.show_message(exc.message, "error")
            return False
        self._handle_logged_in(user)
        return True

    def logout(self) -> None:
        self.api.logout()
        self._loaded.clear()
        self._pending_page = None
        self._apply_auth_state()
        self._show_login_page("Sesión cerrada. ¡Hasta pronto!", "info")
        self.statusBar().showMessage("Sesión cerrada.", 4000)

    def _handle_auth_lost(self) -> None:
        self._loaded.clear()
        self._apply_auth_state()
        self._show_login_page(
            "Tu sesión expiró o fue revocada. Inicia sesión nuevamente.", "warning"
        )

    # --------------------------------------------------------- navegación
    def _navigate(self, key: str, *, force_refresh: bool = False) -> None:
        meta = PAGE_META.get(key)
        if meta is None or key not in self.pages:
            return
        _title, admin_only, requires_auth = meta
        if requires_auth and not self.api.is_authenticated:
            self._pending_page = key
            self._show_login_page("Inicia sesión para acceder a esta sección del panel.", "info")
            return
        if admin_only and not self.api.is_admin:
            self.statusBar().showMessage(
                "Solo un administrador puede acceder a esta sección.", 4000
            )
            return

        page = self.pages[key]
        self.current_key = key
        self.stack.setCurrentWidget(page)
        self.topbar_title.setText(meta[0])
        self.nav_group.setExclusive(False)
        for nav_key, button in self.nav_buttons.items():
            button.setChecked(nav_key == key)
        self.nav_group.setExclusive(True)

        # Las páginas se recargan siempre al entrar para mostrar información fresca
        # (pedidos nuevos, stock actualizado, cambios de configuración, etc.).
        page.refresh()  # type: ignore[attr-defined]
        self._loaded.add(key)

    def _invalidate_pages(self, *, include_server: bool = False) -> None:
        if include_server:
            self._loaded.clear()
        else:
            self._loaded.discard("server")

    # ------------------------------------------------------------ servidor
    def start_server(self) -> bool:
        if self.server.is_running:
            self.server_page.refresh()
            self._update_server_indicators()
            return True
        return self.server_page.start_server()

    def stop_server(self) -> None:
        if self.server.is_running:
            self.server.stop()
        self.server_page.refresh()
        self._handle_server_status_changed()

    def _handle_server_status_changed(self) -> None:
        self._update_server_indicators()
        running = self.server.is_running
        if running:
            self._loaded.clear()
            if (
                self.current_key in PAGE_META
                and self.current_key != "server"
                and self.api.is_authenticated
            ):
                page = self.pages[self.current_key]
                page.refresh()  # type: ignore[attr-defined]
                self._loaded.add(self.current_key)

    def _update_server_indicators(self) -> None:
        running = self.server.is_running
        widgets.set_badge(
            self.server_chip,
            "Servidor en línea" if running else "Servidor detenido",
            "success" if running else "danger",
        )
        self.open_web_button.setEnabled(running)
        self.status_label.setText(
            f"Servidor: {'en ejecución' if running else 'detenido'} · {self.server.local_base} · "
            f"Datos: {self.settings.data_dir}"
        )

    def _open_web_store(self) -> None:
        if self.server.is_running:
            widgets.open_url(f"{self.server.local_base}/")

    def _handle_settings_saved(self) -> None:
        self.currency.load(self.api)
        self._invalidate_pages()
        self._apply_auth_state()
        self.statusBar().showMessage(
            "Configuración guardada. Los cambios ya se aplican en la tienda.", 5000
        )

    def _handle_database_restored(self) -> None:
        self.api.clear_session()
        self._loaded.clear()
        self._pending_page = None
        self._apply_auth_state()
        self.login_page.password_input.clear()
        self._navigate("server")
        self._show_login_after_restore()

    def _show_login_after_restore(self) -> None:
        # El respaldo puede contener otras cuentas: se solicita iniciar sesión de nuevo.
        self._pending_page = "dashboard"
        self._show_login_page(
            "Respaldo restaurado correctamente. Inicia sesión nuevamente con las cuentas "
            "incluidas en el respaldo.",
            "success",
        )

    # ------------------------------------------------------------- cierre
    def closeEvent(self, event) -> None:  # noqa: N802 - API de Qt
        self._status_timer.stop()
        with contextlib.suppress(Exception):  # pragma: no cover - cierre defensivo
            self.server.stop()
        self.api.close()
        super().closeEvent(event)
