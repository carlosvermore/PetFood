"""Punto de entrada de PetFood Hub (aplicación de escritorio PySide6)."""

from __future__ import annotations

import argparse
import contextlib
import logging
import os
import queue
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from petfood_api.config import Settings
from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from .bootstrap import get_setup_state, prepare_database
from .config import (
    DesktopPreferences,
    build_settings,
    find_available_port,
    is_port_free,
    load_preferences,
    preferences_path,
    resolve_data_dir,
    save_preferences,
)
from .firewall_setup import (
    apply_lan_fix,
    inspect_lan_access,
    should_configure_on_startup,
)
from .main_window import MainWindow
from .server import ApiServer, setup_logging
from .setup_wizard import SetupWizard
from .theme import apply_theme


def ensure_standard_streams() -> None:
    """Evita fallos de librerías que usan sys.stdout/stderr en el ejecutable sin consola.

    PyInstaller en modo ventana (console=False) deja ambos flujos en None cuando se
    abre con doble clic desde el Explorador; uvicorn y otros módulos asumen que existen.
    """
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            stream = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115 - vive todo el proceso
            setattr(sys, name, stream)


def _record_unhandled_exception(exc_type, exc, tb) -> None:  # type: ignore[no-untyped-def]
    """Registra en petfood.log las excepciones no controladas (incluidos slots de Qt)."""
    if issubclass(exc_type, KeyboardInterrupt):
        return
    logging.getLogger("petfood.desktop").error(
        "Excepción no controlada", exc_info=(exc_type, exc, tb)
    )


def prepare_lan_access_before_startup(
    window: MainWindow,
    port: int,
    on_ready: Callable[[], None],
) -> None:
    """Verifica firewall/red y, si hace falta, pide UAC antes de iniciar el servidor."""
    results: queue.Queue[tuple[bool, Any]] = queue.Queue()
    state: dict[str, Any] = {"stage": "inspect", "lan_ip": None}
    timer = QTimer(window)
    timer.setInterval(120)

    def stop_timer() -> None:
        timer.stop()
        timer.deleteLater()

    def start_worker(action: Callable[[], Any]) -> None:
        def worker() -> None:
            try:
                results.put((True, action()))
            except Exception as exc:  # noqa: BLE001 - se informa en la interfaz
                results.put((False, exc))

        threading.Thread(target=worker, name="petfood-lan-startup", daemon=True).start()

    def fail(message: str) -> None:
        stop_timer()
        window.statusBar().clearMessage()
        QMessageBox.warning(
            window,
            "PetFood Hub",
            f"{message}\n\nEl servidor no se inició automáticamente. Configura el acceso en la "
            "sección «Servidor» y luego inícialo manualmente.",
        )
        window.statusBar().showMessage(
            "Servidor no iniciado: configura el firewall/red local en la sección Servidor.",
            15000,
        )
        with contextlib.suppress(Exception):
            window._navigate("server")  # type: ignore[attr-defined]

    def poll() -> None:
        try:
            success, value = results.get_nowait()
        except queue.Empty:
            return
        stage = state["stage"]
        if not success:
            fail(f"No se pudo verificar o configurar el acceso desde la red local:\n{value}")
            return

        if stage == "inspect":
            lan_ip, status = value
            if not lan_ip or not status.needs_attention:
                stop_timer()
                window.statusBar().clearMessage()
                on_ready()
                return
            state["lan_ip"] = lan_ip
            window.statusBar().showMessage(
                "Se necesita configurar el firewall para el acceso desde la red local…", 0
            )
            question = QMessageBox(window)
            question.setIcon(QMessageBox.Icon.Warning)
            question.setWindowTitle("Configurar acceso desde la red local")
            question.setText(
                "Windows Firewall está bloqueando la conexión desde otros dispositivos."
            )
            question.setInformativeText(
                "PetFood Hub necesita permisos de administrador para crear la regla de firewall "
                "y, si es necesario, marcar la red Wi-Fi/Ethernet actual como Privada. Windows "
                "mostrará un aviso de permisos (UAC).\n\n¿Deseas configurarlo ahora?"
            )
            question.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            question.setDefaultButton(QMessageBox.StandardButton.Yes)
            if question.exec() != QMessageBox.StandardButton.Yes:
                fail(
                    "No se configuró el acceso desde la red local. Otros dispositivos no podrán "
                    "conectarse hasta configurar el firewall y la red."
                )
                return
            state["stage"] = "apply"
            window.statusBar().showMessage("Configurando firewall y red local…", 0)
            start_worker(lambda: apply_lan_fix(port, str(state["lan_ip"])))
            return

        outcome = value
        if not outcome.ok:
            fail(outcome.message)
            return
        stop_timer()
        window.statusBar().clearMessage()
        window.statusBar().showMessage("Acceso desde la red local configurado.", 5000)
        on_ready()

    timer.timeout.connect(poll)
    timer.start()
    window.statusBar().showMessage("Verificando acceso desde la red local…", 0)
    start_worker(lambda: inspect_lan_access(port))


def prepare_runtime(
    data_dir_override: str | Path | None = None,
) -> tuple[Settings, DesktopPreferences]:
    """Resuelve la carpeta de datos, preferencias y un puerto libre para el servidor."""
    data_dir = resolve_data_dir(data_dir_override)
    data_dir.mkdir(parents=True, exist_ok=True)
    existed = preferences_path(data_dir).is_file()
    prefs = load_preferences(data_dir)
    if not is_port_free(prefs.host, prefs.port):
        start = prefs.port + 1 if prefs.port < 65535 else 1024
        prefs.port = find_available_port(start, prefs.host)
        save_preferences(data_dir, prefs)
    elif not existed:
        save_preferences(data_dir, prefs)
    settings = build_settings(data_dir, prefs)
    return settings, prefs


def main(argv: list[str] | None = None) -> int:
    ensure_standard_streams()
    raw_args = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog="petfood-hub",
        description="PetFood Hub: servidor local y panel administrativo de tu tienda.",
    )
    parser.add_argument(
        "--data-dir",
        default=None,
        help="Carpeta de datos (por defecto %%LOCALAPPDATA%%/PetFood en Windows).",
    )
    known, qt_args = parser.parse_known_args(raw_args)

    app = QApplication.instance()
    if app is None:
        app = QApplication([sys.argv[0] if sys.argv else "petfood-hub", *qt_args])
    app.setApplicationName("PetFood Hub")
    app.setOrganizationName("PetFood")
    apply_theme(app)
    font = app.font()
    font.setPointSize(10)
    app.setFont(font)

    try:
        settings, prefs = prepare_runtime(known.data_dir)
        setup_logging(settings)
        prepare_database(settings)
    except Exception as exc:  # noqa: BLE001 - se informa al usuario antes de cerrar
        QMessageBox.critical(
            None,
            "PetFood Hub",
            f"No se pudo preparar la base de datos local:\n{exc}",
        )
        return 1
    sys.excepthook = _record_unhandled_exception

    icon_path = settings.media_dir / "seed" / "brand" / "icon-192.png"
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))

    credentials: tuple[str, str] | None = None
    if not get_setup_state(settings)["has_admin"]:
        wizard = SetupWizard(settings)
        if wizard.exec() != QDialog.DialogCode.Accepted or wizard.credentials is None:
            return 0
        credentials = wizard.credentials
        # La eleccion sobre los datos de demostracion se guarda para los proximos inicios.
        prefs.seed_demo_data = bool(wizard.seed_demo_check.isChecked())
        save_preferences(settings.data_dir, prefs)
        settings = build_settings(settings.data_dir, prefs)

    server = ApiServer(settings)
    window = MainWindow(settings, server, auto_start=False)
    window.show()

    auto_start = prefs.auto_start_server or credentials is not None

    def complete_startup() -> None:
        try:
            if auto_start:
                window.start_server()
            if credentials is not None:
                window.login_with(*credentials)
        except Exception as exc:  # noqa: BLE001 - nunca debe fallar en silencio un slot de Qt
            logging.getLogger("petfood.desktop").exception("Error durante el arranque")
            QMessageBox.critical(
                window,
                "PetFood Hub",
                f"Ocurrió un error inesperado durante el arranque:\n{exc}",
            )

    def startup() -> None:
        try:
            if auto_start and should_configure_on_startup(settings.host):
                prepare_lan_access_before_startup(window, settings.port, complete_startup)
                return
            complete_startup()
        except Exception as exc:  # noqa: BLE001 - nunca debe fallar en silencio un slot de Qt
            logging.getLogger("petfood.desktop").exception("Error durante el arranque")
            QMessageBox.critical(
                window,
                "PetFood Hub",
                f"Ocurrió un error inesperado durante el arranque:\n{exc}",
            )

    QTimer.singleShot(80, startup)
    return int(app.exec())
