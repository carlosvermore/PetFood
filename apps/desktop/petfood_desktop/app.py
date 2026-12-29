"""Punto de entrada de PetFood Hub (aplicación de escritorio PySide6)."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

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
from .main_window import MainWindow
from .server import ApiServer, setup_logging
from .setup_wizard import SetupWizard
from .theme import STYLESHEET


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
    app.setStyleSheet(STYLESHEET)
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

    def startup() -> None:
        try:
            if prefs.auto_start_server or credentials is not None:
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

    QTimer.singleShot(80, startup)
    return int(app.exec())
