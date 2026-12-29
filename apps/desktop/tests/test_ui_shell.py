"""Pruebas de interfaz del asistente inicial, login, página de servidor y ventana principal."""

from __future__ import annotations

from pathlib import Path

from petfood_api.config import Settings
from petfood_api.models import StoreConfig
from petfood_desktop import widgets
from petfood_desktop.api_client import DesktopApi
from petfood_desktop.bootstrap import get_setup_state, open_session
from petfood_desktop.login_page import LoginPage
from petfood_desktop.main_window import MainWindow
from petfood_desktop.pages.server_page import ServerPage
from petfood_desktop.server import ApiServer
from petfood_desktop.setup_wizard import SetupWizard
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QDialog, QFrame, QLabel, QPushButton
from ui_helpers import create_order, create_staff, register_customer

# ---------------------------------------------------------------------------
# Asistente de primera ejecución
# ---------------------------------------------------------------------------


def test_setup_wizard_validates_and_creates_admin(qtbot, uninitialized_settings: Settings):
    wizard = SetupWizard(uninitialized_settings)
    qtbot.addWidget(wizard)
    wizard.show()

    # Por defecto se ofrecen datos de demostración para mostrar el sistema en funcionamiento
    assert wizard.seed_demo_check.isChecked() is True

    # 1) Campos vacíos / inválidos
    wizard.store_input.setText("")
    wizard.name_input.setText("")
    wizard.email_input.setText("correo-malo")
    wizard.password_input.setText("corta")
    wizard.confirm_input.setText("otra")
    qtbot.mouseClick(wizard.submit_button, Qt.MouseButton.LeftButton)
    assert wizard.result() != QDialog.DialogCode.Accepted
    assert wizard.created_admin is None
    assert wizard.banner.isVisible()
    assert "Revisa los campos" in wizard.banner.text()
    assert wizard.store_field.error_label.isVisible()
    assert wizard.email_field.error_label.isVisible()
    assert wizard.password_field.error_label.isVisible()
    assert wizard.confirm_field.error_label.isVisible()

    # 2) Contraseñas que no coinciden
    wizard.store_input.setText("PetFood La Casa")
    wizard.name_input.setText("Laura Gómez")
    wizard.email_input.setText("laura@petfood.com")
    wizard.password_input.setText("Segura1234!")
    wizard.confirm_input.setText("Segura12345!")
    qtbot.mouseClick(wizard.submit_button, Qt.MouseButton.LeftButton)
    assert wizard.created_admin is None
    assert "no coinciden" in wizard.confirm_field.error_label.text()

    # 3) Datos válidos
    wizard.confirm_input.setText("Segura1234!")
    with qtbot.waitSignal(wizard.accepted, timeout=5000):
        qtbot.mouseClick(wizard.submit_button, Qt.MouseButton.LeftButton)
    assert wizard.result() == QDialog.DialogCode.Accepted
    assert wizard.created_admin is not None
    assert wizard.created_admin["email"] == "laura@petfood.com"
    assert wizard.credentials == ("laura@petfood.com", "Segura1234!")

    state = get_setup_state(uninitialized_settings)
    assert state["has_admin"] is True
    assert state["store_name"] == "PetFood La Casa"


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


def test_login_page_shows_errors_and_emits_on_success(qtbot, running_server):
    api = DesktopApi(running_server.local_base)
    page = LoginPage(api)
    qtbot.addWidget(page)
    page.show()
    try:
        # Sin datos
        page.email_input.clear()
        page.password_input.clear()
        qtbot.mouseClick(page.login_button, Qt.MouseButton.LeftButton)
        assert "Completa correo y contraseña" in page.banner.text()
        assert page.email_field.error_label.isVisible()

        # Credenciales incorrectas (401 del backend)
        page.email_input.setText("admin@petfood.com")
        page.password_input.setText("ClaveMala123!")
        qtbot.mouseClick(page.login_button, Qt.MouseButton.LeftButton)
        assert page.banner.isVisible()
        assert api.is_authenticated is False
        assert not page.password_input.text()

        # Credenciales correctas
        page.password_input.setText("Admin1234!")
        with qtbot.waitSignal(page.logged_in, timeout=10000) as blocker:
            qtbot.mouseClick(page.login_button, Qt.MouseButton.LeftButton)
        assert blocker.args[0]["email"] == "admin@petfood.com"
        assert api.is_authenticated is True
        assert api.is_admin is True
    finally:
        api.close()


# ---------------------------------------------------------------------------
# Página del servidor
# ---------------------------------------------------------------------------


def test_server_page_start_backup_restore_and_stop(qtbot, desktop_settings: Settings, monkeypatch):
    server = ApiServer(desktop_settings)
    restored_calls: list[bool] = []
    status_calls: list[bool] = []

    page = ServerPage(
        desktop_settings,
        server,
        on_restored=lambda: restored_calls.append(True),
        on_status_changed=lambda: status_calls.append(True),
    )
    qtbot.addWidget(page)
    page.show()
    try:
        assert page.status_badge.text() == "Detenido"
        assert page.start_button.isEnabled() and not page.stop_button.isEnabled()

        # Iniciar servidor
        qtbot.mouseClick(page.start_button, Qt.MouseButton.LeftButton)
        qtbot.waitUntil(lambda: server.is_running, timeout=30000)
        assert page.status_badge.text() == "En ejecución"
        assert "iniciado" in page.banner.text().lower()
        assert not page.start_button.isEnabled() and page.stop_button.isEnabled()
        assert page.open_store_button.isEnabled()
        assert server.last_error is None
        assert status_calls

        # La URL local se muestra y se puede copiar
        page._copy_url("http://192.168.1.50:8000")
        assert "192.168.1.50:8000" in page.lan_feedback.text()
        assert page.local_url_label.text().startswith("http://127.0.0.1:")

        # Actividad reciente contiene el inicio del servidor
        assert "iniciado" in page.logs_view.toPlainText().lower()

        # Crear respaldo
        qtbot.mouseClick(page.create_backup_button, Qt.MouseButton.LeftButton)
        assert page.backups_table.rowCount() == 1
        assert "Respaldo creado" in page.backup_banner.text()
        archive = Path(desktop_settings.backup_dir).glob("petfood-backup-*.zip")
        assert list(archive)

        # Modificar la base y restaurar el respaldo
        with open_session(desktop_settings) as db:
            config = db.get(StoreConfig, 1)
            assert config is not None
            config.store_name = "Tienda Alterada"
            db.commit()

        page.backups_table.selectRow(0)
        monkeypatch.setattr(widgets, "confirm", lambda *args, **kwargs: True)
        qtbot.mouseClick(page.restore_backup_button, Qt.MouseButton.LeftButton)
        qtbot.waitUntil(lambda: server.is_running, timeout=30000)
        assert restored_calls == [True]
        assert "restaurado correctamente" in page.backup_banner.text().lower()
        with open_session(desktop_settings) as db:
            config = db.get(StoreConfig, 1)
            assert config is not None
            assert config.store_name == "PetFood Pruebas"

        # Restaurar sin selección solo informa
        page.backups_table.clearSelection()
        page._restore_selected()
        assert "Selecciona primero un respaldo" in page.backup_banner.text()

        # Detener: si se cancela la confirmación, sigue en ejecución
        monkeypatch.setattr(widgets, "confirm", lambda *args, **kwargs: False)
        qtbot.mouseClick(page.stop_button, Qt.MouseButton.LeftButton)
        assert server.is_running

        # Reiniciar y luego detener de verdad
        page._restart_server()
        qtbot.waitUntil(lambda: server.is_running, timeout=30000)
        monkeypatch.setattr(widgets, "confirm", lambda *args, **kwargs: True)
        qtbot.mouseClick(page.stop_button, Qt.MouseButton.LeftButton)
        qtbot.waitUntil(lambda: not server.is_running, timeout=15000)
        assert page.status_badge.text() == "Detenido"
        assert page.start_button.isEnabled() and not page.stop_button.isEnabled()
    finally:
        server.stop()


def test_server_page_error_when_port_busy(qtbot, desktop_settings: Settings):
    import socket

    server = ApiServer(desktop_settings)
    page = ServerPage(desktop_settings, server)
    qtbot.addWidget(page)
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.bind(("127.0.0.1", desktop_settings.port))
    blocker.listen(1)
    try:
        assert page.start_server() is False
        assert "uso" in page.banner.text().lower() or "uso" in page.error_banner.text().lower()
        assert page.status_badge.text() == "Detenido"
    finally:
        blocker.close()
        server.stop()


def test_server_page_warns_when_firewall_blocks_lan(qtbot, desktop_settings: Settings, monkeypatch):
    from petfood_desktop import network_status
    from petfood_desktop.pages import server_page as server_page_module

    settings = desktop_settings.model_copy(update={"host": "0.0.0.0"})
    holder = {
        "status": network_status.FirewallStatus(
            supported=True,
            interface_alias="Wi-Fi",
            profile_name="VERGARA-5G",
            network_category="Public",
            firewall_enabled=True,
            rule_allows=False,
            executable=r"C:\PetFoodHub\PetFoodHub.exe",
        )
    }
    monkeypatch.setattr(
        server_page_module,
        "lan_urls",
        lambda port: [f"http://192.168.1.61:{port}"],
    )
    monkeypatch.setattr(
        server_page_module,
        "diagnose_lan_access",
        lambda *args, **kwargs: holder["status"],
    )

    server = ApiServer(settings)
    page = ServerPage(settings, server)
    qtbot.addWidget(page)
    page.show()
    try:
        qtbot.waitUntil(lambda: page._diag_status is not None, timeout=5000)
        assert not page.firewall_banner.isHidden()
        assert "Pública" in page.firewall_banner.text()
        assert f"TCP {settings.port}" in page.firewall_banner.text()
        assert not page.copy_firewall_button.isHidden()

        page._copy_firewall_command()
        assert "Comando de firewall copiado" in page.lan_feedback.text()
        clipboard = QApplication.clipboard()
        assert clipboard is not None
        assert f"LocalPort {settings.port}" in clipboard.text()

        holder["status"] = network_status.FirewallStatus(
            supported=True,
            interface_alias="Wi-Fi",
            profile_name="VERGARA-5G",
            network_category="Public",
            firewall_enabled=True,
            local_rules_allowed=False,
            rule_allows=False,
        )
        page._refresh_network(force_diagnostics=True)
        qtbot.waitUntil(
            lambda: (
                page._diag_status is not None
                and page._diag_status.local_rules_allowed is False
                and not page.firewall_banner.isHidden()
            ),
            timeout=5000,
        )
        assert "no aplica reglas locales" in page.firewall_banner.text()
        page._copy_firewall_command()
        assert 'Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private' in (
            clipboard.text()
        )

        holder["status"] = network_status.FirewallStatus(
            supported=True,
            profile_name="VERGARA-5G",
            network_category="Public",
            firewall_enabled=True,
            local_rules_allowed=True,
            rule_allows=True,
        )
        page._refresh_network(force_diagnostics=True)
        qtbot.waitUntil(
            lambda: page._diag_status is not None and page.firewall_banner.isHidden(),
            timeout=5000,
        )
        assert page.copy_firewall_button.isHidden()
    finally:
        server.stop()


# ---------------------------------------------------------------------------
# Ventana principal
# ---------------------------------------------------------------------------


def test_sidebar_section_captions_look_and_behave_as_non_clickable_labels(
    qtbot, desktop_settings: Settings, running_server
):
    window = MainWindow(desktop_settings, running_server, auto_start=False)
    qtbot.addWidget(window)
    try:
        assert set(window.nav_section_labels) == {"OPERACIÓN", "CATÁLOGO", "ADMINISTRACIÓN"}
        for caption in window.nav_section_labels.values():
            assert type(caption) is QLabel
            assert isinstance(caption, QLabel) and not isinstance(caption, QPushButton)
            assert caption.objectName() == "sidebarSection"
            assert caption.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            assert caption.focusPolicy() == Qt.FocusPolicy.NoFocus
            assert caption.cursor().shape() != Qt.CursorShape.PointingHandCursor
        dividers = window.findChildren(QFrame, "sidebarDivider")
        assert len(dividers) == len(window.nav_section_labels) - 1
        for button in window.nav_buttons.values():
            assert isinstance(button, QPushButton)
            assert button.cursor().shape() == Qt.CursorShape.PointingHandCursor
    finally:
        window.close()


def test_main_window_login_navigation_orders_and_logout(
    qtbot, desktop_settings: Settings, running_server
):
    window = MainWindow(desktop_settings, running_server, auto_start=False)
    qtbot.addWidget(window)
    window.show()
    try:
        # Estado inicial: login visible, sin sesión y sin secciones de administrador
        assert window.current_key == "login"
        assert window.topbar_title.text() == "Iniciar sesión"
        assert "Sin sesión" in window.user_chip.text()
        assert window.nav_buttons["users"].isHidden()
        assert window.nav_buttons["settings"].isHidden()
        assert window.nav_buttons["audit"].isHidden()

        # Intentar entrar a una sección protegida redirige al login
        qtbot.mouseClick(window.nav_buttons["orders"], Qt.MouseButton.LeftButton)
        assert window.current_key == "login"
        assert window._pending_page == "orders"
        assert "Inicia sesión" in window.login_page.banner.text()

        # Inicio de sesión programático (como tras el asistente) entra a la página pendiente
        assert window.login_with("admin@petfood.com", "Admin1234!") is True
        assert window.api.is_authenticated
        assert window.current_key == "orders"
        assert window.stack.currentWidget() is window.pages["orders"]
        for key in ("users", "settings", "audit"):
            assert not window.nav_buttons[key].isHidden()
        assert "Administradora Prueba" in window.user_chip.text()

        # Crear un pedido real y refrescar el tablero
        token, _ = register_customer(running_server)
        order = create_order(running_server, token, quantity=2)
        qtbot.mouseClick(window.nav_buttons["dashboard"], Qt.MouseButton.LeftButton)
        assert window.current_key == "dashboard"
        dashboard = window.dashboard_page
        assert dashboard.data is not None
        assert dashboard.data["orders_total"] == 1
        assert dashboard.kpis["orders_open"].value_label.text() == "1"
        assert dashboard.recent_table.rowCount() == 1
        assert dashboard.status_table.rowCount() == 7

        # Gestionar el pedido desde la bandeja
        qtbot.mouseClick(window.nav_buttons["orders"], Qt.MouseButton.LeftButton)
        orders_page = window.orders_page
        assert orders_page.table.rowCount() == 1
        assert order["code"] in orders_page.detail_title.text()
        assert set(orders_page.action_buttons) == {"CONFIRMED", "CANCELLED"}
        qtbot.mouseClick(orders_page.action_buttons["CONFIRMED"], Qt.MouseButton.LeftButton)
        assert orders_page.selected is not None
        assert orders_page.selected["status"] == "CONFIRMED"
        assert "confirmado" in orders_page.banner.text().lower()

        # Registrar pago y verificar que desaparece el botón de pago
        assert orders_page.pay_button is not None
        qtbot.mouseClick(orders_page.pay_button, Qt.MouseButton.LeftButton)
        assert orders_page.selected is not None
        assert orders_page.selected["payment_status"] == "PAID"
        assert orders_page.pay_button is None

        # Cambiar a Configuración (solo admin) y navegar a productos
        qtbot.mouseClick(window.nav_buttons["settings"], Qt.MouseButton.LeftButton)
        assert window.current_key == "settings"
        assert window.settings_page.store_name_input.text() == "PetFood Pruebas"
        qtbot.mouseClick(window.nav_buttons["products"], Qt.MouseButton.LeftButton)
        assert window.current_key == "products"
        assert window.products_page.table.rowCount() == 10

        # Cerrar sesión
        qtbot.mouseClick(window.logout_button, Qt.MouseButton.LeftButton)
        assert window.current_key == "login"
        assert not window.api.is_authenticated
        assert "Sin sesión" in window.user_chip.text()
        assert "Sesión cerrada" in window.login_page.banner.text()
    finally:
        window.close()


def test_main_window_staff_does_not_see_admin_sections(
    qtbot, desktop_settings: Settings, running_server
):
    admin_api = DesktopApi(running_server.local_base)
    admin_api.login("admin@petfood.com", "Admin1234!")
    create_staff(admin_api)
    admin_api.close()

    window = MainWindow(desktop_settings, running_server, auto_start=False)
    qtbot.addWidget(window)
    window.show()
    try:
        assert window.login_with("staff@petfood.com", "Staff1234!") is True
        assert window.current_key == "dashboard"
        for key in ("users", "settings", "audit"):
            assert window.nav_buttons[key].isHidden()
        # Aunque se invoque la navegación, no entra a una sección de administrador
        window._navigate("settings")
        assert window.current_key != "settings"
        assert "Solo un administrador" in window.statusBar().currentMessage()
        # Las secciones operativas sí están disponibles
        window._navigate("products")
        assert window.current_key == "products"
        assert window.products_page.table.rowCount() == 10
    finally:
        window.close()


def test_main_window_handles_auth_loss_and_restore(
    qtbot, desktop_settings: Settings, running_server
):
    window = MainWindow(desktop_settings, running_server, auto_start=False)
    qtbot.addWidget(window)
    window.show()
    try:
        assert window.login_with("admin@petfood.com", "Admin1234!") is True
        assert window.current_key == "dashboard"

        # Simula una sesión revocada: la siguiente petición devuelve 401 y no hay refresh válido
        window.api._access_token = "token-invalido"
        window.api._refresh_token = "refresh-invalido-1234567890"
        window.orders_page.refresh()
        qtbot.waitUntil(lambda: window.current_key == "login", timeout=5000)
        assert "sesión expiró" in window.login_page.banner.text().lower()
        assert not window.api.is_authenticated

        # Tras restaurar un respaldo se limpia la sesión y se pide iniciar sesión de nuevo
        assert window.login_with("admin@petfood.com", "Admin1234!") is True
        window._handle_database_restored()
        assert window.current_key == "login"
        assert not window.api.is_authenticated
        assert "Respaldo restaurado" in window.login_page.banner.text()
    finally:
        window.close()


def test_login_with_wrong_credentials_shows_banner(
    qtbot, desktop_settings: Settings, running_server
):
    window = MainWindow(desktop_settings, running_server, auto_start=False)
    qtbot.addWidget(window)
    window.show()
    try:
        assert window.login_with("admin@petfood.com", "MalaClave1!") is False
        assert window.current_key == "login"
        assert window.login_page.banner.isVisible()
        assert not window.api.is_authenticated
    finally:
        window.close()
