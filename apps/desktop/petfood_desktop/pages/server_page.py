"""Página «Servidor»: control del API embebido, acceso LAN, QR, respaldos y actividad."""

from __future__ import annotations

import contextlib
import sys
import threading
from collections.abc import Callable
from functools import partial
from pathlib import Path
from urllib.parse import urlsplit

from petfood_api.config import Settings
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from .. import widgets
from ..backups import BackupError, create_backup, describe_backup, list_backups, restore_backup
from ..config import host_exposes_lan, lan_urls, local_url, qr_png_bytes
from ..formatting import format_datetime
from ..network_status import FirewallStatus, diagnose_lan_access, firewall_rule_command
from ..server import RING_HANDLER, ApiServer
from .base import BasePage


class ServerPage(BasePage):
    diagnostics_ready = Signal(object)

    def __init__(
        self,
        settings: Settings,
        server: ApiServer,
        *,
        on_restored: Callable[[], None] | None = None,
        on_status_changed: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.server = server
        self.on_restored = on_restored
        self.on_status_changed = on_status_changed
        self._lan_urls: list[str] = []
        self._primary_lan: str | None = None
        self._last_running: bool | None = None
        self._diag_key: tuple[str, int, str] | None = None
        self._diag_running = False
        self._diag_status: FirewallStatus | None = None
        self.diagnostics_ready.connect(self._apply_diagnostics)

        self._build_ui()
        self._timer = QTimer(self)
        self._timer.setInterval(4000)
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        self.refresh()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        header = widgets.PageHeader(
            "Servidor local",
            "Este equipo aloja la API y la tienda web de PetFood. Comparte la dirección de la "
            "red local para que tus clientes compren desde el navegador o la app Android.",
        )
        self.status_badge = widgets.badge_label("Comprobando…", "neutral")
        self.start_button = widgets.button(
            "Iniciar servidor", "primary", on_click=self._start_server
        )
        self.stop_button = widgets.button("Detener", on_click=self._stop_server)
        self.restart_button = widgets.button("Reiniciar", on_click=self._restart_server)
        header.add_action(self.status_badge)
        header.add_action(self.start_button)
        header.add_action(self.stop_button)
        header.add_action(self.restart_button)
        self.body.addWidget(header)

        self.banner = widgets.Banner()
        self.body.addWidget(self.banner)

        # --- Estado -------------------------------------------------------
        state_card = widgets.Card("Estado del servidor")
        self.state_label = QLabel("—")
        self.state_label.setProperty("role", "h2")
        state_card.body.addWidget(self.state_label)

        self.local_url_label = QLabel("—")
        self.local_url_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.local_url_label.setStyleSheet("font-size: 15px; font-weight: 800; color: #0f766e;")
        state_card.body.addWidget(self.local_url_label)

        self.host_label = QLabel("")
        self.host_label.setProperty("role", "muted")
        state_card.body.addWidget(self.host_label)

        self.error_banner = widgets.Banner()
        state_card.body.addWidget(self.error_banner)

        state_actions = QHBoxLayout()
        state_actions.setSpacing(8)
        self.open_store_button = widgets.button(
            "Abrir tienda en navegador", "primary", on_click=self._open_store
        )
        self.open_web_admin_button = widgets.button(
            "Abrir panel web", on_click=self._open_web_admin
        )
        self.copy_local_button = widgets.button(
            "Copiar URL local",
            "ghost",
            on_click=lambda: self._copy_url(local_url(self.settings.port)),
        )
        state_actions.addWidget(self.open_store_button)
        state_actions.addWidget(self.open_web_admin_button)
        state_actions.addWidget(self.copy_local_button)
        state_actions.addStretch(1)
        state_card.body.addLayout(state_actions)
        self.body.addWidget(state_card)

        # --- Red local y respaldos ---------------------------------------
        columns = QHBoxLayout()
        columns.setSpacing(16)

        lan_card = widgets.Card(
            "Acceso desde la red local",
            "Los dispositivos deben estar conectados a la misma red Wi-Fi o Ethernet que este "
            "equipo.",
        )
        self.lan_layout = QVBoxLayout()
        self.lan_layout.setSpacing(6)
        lan_card.body.addLayout(self.lan_layout)

        self.qr_label = QLabel()
        self.qr_label.setFixedSize(170, 170)
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_label.setStyleSheet(
            "background: #ffffff; border: 1px solid #d5f1ec; border-radius: 16px; padding: 6px;"
            "color: #48605f; font-size: 11px;"
        )
        lan_card.body.addWidget(self.qr_label, alignment=Qt.AlignmentFlag.AlignCenter)

        lan_hint = QLabel(
            "Escanea el código QR con la cámara del celular o comparte la URL. "
            "La conexión viaja sin cifrar por tu red local: úsala solo en redes de confianza."
        )
        lan_hint.setProperty("role", "muted")
        lan_hint.setWordWrap(True)
        lan_card.body.addWidget(lan_hint)

        self.firewall_banner = widgets.Banner()
        lan_card.body.addWidget(self.firewall_banner)

        lan_actions = QHBoxLayout()
        lan_actions.setSpacing(8)
        self.copy_lan_button = widgets.button(
            "Copiar dirección", "primary", on_click=self._copy_primary
        )
        self.refresh_network_button = widgets.button(
            "Actualizar red", on_click=lambda: self._refresh_network(force_diagnostics=True)
        )
        self.copy_firewall_button = widgets.button(
            "Copiar comando de firewall",
            "ghost",
            on_click=self._copy_firewall_command,
        )
        self.copy_firewall_button.hide()
        lan_actions.addWidget(self.copy_lan_button)
        lan_actions.addWidget(self.refresh_network_button)
        lan_actions.addWidget(self.copy_firewall_button)
        lan_actions.addStretch(1)
        lan_card.body.addLayout(lan_actions)

        self.lan_feedback = QLabel("")
        self.lan_feedback.setProperty("role", "muted")
        self.lan_feedback.setWordWrap(True)
        lan_card.body.addWidget(self.lan_feedback)
        columns.addWidget(lan_card, 1)

        backups_card = widgets.Card(
            "Respaldos de la base de datos",
            "Los respaldos incluyen la base SQLite y las imágenes subidas. Restaurar reemplaza "
            "los datos actuales.",
        )
        self.backups_table = widgets.DataTable(
            ["Archivo", "Creado", "Tamaño", "Etiqueta"], stretch_column=0
        )
        self.backups_table.setMinimumHeight(230)
        backups_card.body.addWidget(self.backups_table)

        self.backup_banner = widgets.Banner()
        backups_card.body.addWidget(self.backup_banner)

        backup_actions = QHBoxLayout()
        backup_actions.setSpacing(8)
        self.create_backup_button = widgets.button(
            "Crear respaldo ahora", "primary", on_click=self._create_backup
        )
        self.restore_backup_button = widgets.button(
            "Restaurar seleccionado", on_click=self._restore_selected
        )
        self.open_backups_button = widgets.button(
            "Abrir carpeta",
            "ghost",
            on_click=lambda: widgets.open_folder(str(self.settings.backup_dir)),
        )
        backup_actions.addWidget(self.create_backup_button)
        backup_actions.addWidget(self.restore_backup_button)
        backup_actions.addWidget(self.open_backups_button)
        backup_actions.addStretch(1)
        backups_card.body.addLayout(backup_actions)
        columns.addWidget(backups_card, 1)
        self.body.addLayout(columns)

        # --- Actividad ----------------------------------------------------
        logs_card = widgets.Card("Actividad reciente", "Eventos del servidor local y de la API.")
        logs_card.add_action(widgets.button("Actualizar", "ghost", on_click=self._refresh_logs))
        self.logs_view = QPlainTextEdit()
        self.logs_view.setReadOnly(True)
        self.logs_view.setMinimumHeight(130)
        self.logs_view.setMaximumHeight(200)
        self.logs_view.setStyleSheet(
            "background: #f8fdfc; border: 1px solid #d5f1ec; border-radius: 12px; padding: 8px;"
            "font-family: Consolas, 'Cascadia Mono', monospace; font-size: 11px; color: #33514f;"
        )
        logs_card.body.addWidget(self.logs_view)
        self.body.addWidget(logs_card)

        # --- Datos --------------------------------------------------------
        data_card = widgets.Card(
            "Datos de la aplicación", "Ubicaciones que usa PetFood Hub en este equipo."
        )
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(8)
        self._data_labels: dict[str, QLabel] = {}
        rows = [
            ("data_dir", "Carpeta de datos"),
            ("database", "Base de datos"),
            ("uploads", "Imágenes subidas"),
            ("logs", "Registro (log)"),
            ("backups", "Respaldos"),
        ]
        for index, (key, title) in enumerate(rows):
            caption = QLabel(title)
            caption.setProperty("role", "fieldLabel")
            value = QLabel("—")
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            value.setStyleSheet(
                "font-family: Consolas, 'Cascadia Mono', monospace; font-size: 11px;"
            )
            self._data_labels[key] = value
            grid.addWidget(caption, index, 0)
            grid.addWidget(value, index, 1)
        grid.setColumnStretch(1, 1)
        data_card.body.addLayout(grid)

        data_actions = QHBoxLayout()
        data_actions.setSpacing(8)
        data_actions.addWidget(
            widgets.button(
                "Abrir carpeta de datos",
                on_click=lambda: widgets.open_folder(str(self.settings.data_dir)),
            )
        )
        data_actions.addWidget(
            widgets.button(
                "Abrir carpeta de respaldos",
                "ghost",
                on_click=lambda: widgets.open_folder(str(self.settings.backup_dir)),
            )
        )
        data_actions.addStretch(1)
        data_card.body.addLayout(data_actions)

        port_hint = QLabel(
            "El puerto se configura en desktop.json dentro de la carpeta de datos. Si al iniciar "
            "está ocupado, PetFood Hub elige automáticamente el siguiente puerto libre."
        )
        port_hint.setProperty("role", "muted")
        port_hint.setWordWrap(True)
        data_card.body.addWidget(port_hint)
        self.body.addWidget(data_card)
        self.body.addStretch(1)

    # ----------------------------------------------------------- estado
    def _update_running_state(self, *, notify: bool = True) -> None:
        running = self.server.is_running
        changed = self._last_running is not None and self._last_running != running
        self._last_running = running

        widgets.set_badge(
            self.status_badge,
            "En ejecución" if running else "Detenido",
            "success" if running else "danger",
        )
        self.state_label.setText("Servidor en ejecución" if running else "Servidor detenido")
        self.local_url_label.setText(f"{self.server.local_base}/")
        self.host_label.setText(
            f"Escuchando en {self.settings.host}:{self.settings.port}"
            + (" · accesible desde la red local" if running else "")
        )
        self.start_button.setEnabled(not running)
        self.stop_button.setEnabled(running)
        self.open_store_button.setEnabled(running)
        self.open_web_admin_button.setEnabled(running)

        if self.server.last_error:
            self.error_banner.show_message(self.server.last_error, "error")
        else:
            self.error_banner.clear()

        if changed and notify and self.on_status_changed is not None:
            self.on_status_changed()

    def refresh(self) -> None:
        self._update_running_state(notify=False)
        self._refresh_network()
        self._refresh_backups()
        self._refresh_logs()
        self._update_data_labels()

    def _tick(self) -> None:
        self._update_running_state()
        self._refresh_logs()

    def _update_data_labels(self) -> None:
        self._data_labels["data_dir"].setText(str(self.settings.data_dir))
        self._data_labels["database"].setText(str(self.settings.database_path))
        self._data_labels["uploads"].setText(str(self.settings.uploads_dir))
        self._data_labels["logs"].setText(str(self.settings.log_dir / "petfood.log"))
        self._data_labels["backups"].setText(str(self.settings.backup_dir))

    # ------------------------------------------------------------ red local
    def _refresh_network(self, *, force_diagnostics: bool = False) -> None:
        urls = lan_urls(self.settings.port)
        self._lan_urls = urls
        self._primary_lan = urls[0] if urls else None
        widgets.clear_layout(self.lan_layout)

        if urls:
            for url in urls:
                row_widget = QWidget()
                row = QHBoxLayout(row_widget)
                row.setContentsMargins(0, 0, 0, 0)
                row.setSpacing(8)
                label = QLabel(url)
                label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                label.setStyleSheet("font-size: 14px; font-weight: 800; color: #115e59;")
                copy_button = widgets.button(
                    "Copiar", "ghost", on_click=partial(self._copy_url, url)
                )
                row.addWidget(label, 1)
                row.addWidget(copy_button)
                self.lan_layout.addWidget(row_widget)
        else:
            empty = QLabel(
                "No se detectó una red local activa. Conéctate a una red Wi-Fi o Ethernet y pulsa "
                "«Actualizar red». Mientras tanto, la tienda solo es accesible desde este equipo."
            )
            empty.setProperty("role", "muted")
            empty.setWordWrap(True)
            self.lan_layout.addWidget(empty)

        if self._primary_lan:
            pixmap = widgets.pixmap_from_png(qr_png_bytes(self._primary_lan))
            if not pixmap.isNull():
                self.qr_label.setPixmap(
                    pixmap.scaled(
                        156,
                        156,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
            else:  # pragma: no cover
                self.qr_label.setText("QR no disponible")
        else:
            self.qr_label.setPixmap(QPixmap())
            self.qr_label.setText("Sin red\nlocal")
        self.copy_lan_button.setEnabled(bool(self._primary_lan))
        self._request_diagnostics(force=force_diagnostics)

    def _request_diagnostics(self, *, force: bool = False) -> None:
        if not self._primary_lan or not host_exposes_lan(self.settings.host):
            self._diag_key = None
            self._diag_running = False
            self._diag_status = None
            self._show_firewall_status(None)
            return

        key = (self._primary_lan, self.settings.port, sys.executable)
        if not force and key == self._diag_key and (self._diag_running or self._diag_status):
            return

        lan_ip = urlsplit(self._primary_lan).hostname
        self._diag_key = key
        self._diag_running = True
        self._diag_status = None
        self._show_firewall_status(None)

        def worker() -> None:
            try:
                status = diagnose_lan_access(self.settings.port, lan_ip, sys.executable)
            except Exception:  # noqa: BLE001 - el diagnóstico nunca debe romper la interfaz
                status = FirewallStatus(supported=True, error="Diagnóstico de red fallido.")
            with contextlib.suppress(RuntimeError):  # la página pudo ser destruida
                self.diagnostics_ready.emit((key, status))

        threading.Thread(target=worker, name="petfood-lan-check", daemon=True).start()

    def _apply_diagnostics(self, payload: object) -> None:
        key, status = payload  # type: ignore[misc]
        if key != self._diag_key:
            return
        self._diag_running = False
        self._diag_status = status
        self._show_firewall_status(status)

    def _show_firewall_status(self, status: FirewallStatus | None) -> None:
        message = status.warning_message(self.settings.port) if status is not None else None
        if message:
            self.firewall_banner.show_message(message, "warning")
            self.copy_firewall_button.show()
        else:
            self.firewall_banner.clear()
            self.copy_firewall_button.hide()

    def _copy_firewall_command(self) -> None:
        status = self._diag_status
        command = (
            status.remediation_command(self.settings.port)
            if status is not None
            else firewall_rule_command(self.settings.port)
        )
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(command)
        self.lan_feedback.setText(
            "Comando de firewall copiado. Ejecútalo en PowerShell como administrador y pulsa "
            "«Actualizar red»."
        )

    def _copy_url(self, url: str) -> None:
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(url)
        self.lan_feedback.setText(f"Dirección copiada al portapapeles: {url}")

    def _copy_primary(self) -> None:
        if self._primary_lan:
            self._copy_url(self._primary_lan)
        else:
            self.lan_feedback.setText(
                "No hay una dirección LAN disponible; comparte la URL local solo si estás en "
                "este equipo."
            )

    def _open_store(self) -> None:
        if not self.server.is_running:
            self.banner.show_message(
                "Inicia el servidor para abrir la tienda en el navegador.", "warning"
            )
            return
        widgets.open_url(f"{self.server.local_base}/")

    def _open_web_admin(self) -> None:
        if not self.server.is_running:
            self.banner.show_message("Inicia el servidor para abrir el panel web.", "warning")
            return
        widgets.open_url(f"{self.server.local_base}/admin")

    # ------------------------------------------------------------- respaldos
    def _refresh_backups(self) -> None:
        paths = list_backups(self.settings)
        rows: list[list[str]] = []
        for path in paths:
            info = describe_backup(path)
            rows.append(
                [
                    path.name,
                    format_datetime(info.created_at),
                    f"{max(1, round(info.size_bytes / 1024))} KB",
                    info.label or "—",
                ]
            )
        self.backups_table.set_rows(rows, data=paths)

    def _create_backup(self) -> None:
        self.backup_banner.clear()
        try:
            archive = create_backup(self.settings)
        except (BackupError, OSError) as exc:
            self.backup_banner.show_message(f"No se pudo crear el respaldo: {exc}", "error")
            return
        self._refresh_backups()
        self.backup_banner.show_message(f"Respaldo creado correctamente: {archive.name}", "success")

    def _restore_selected(self) -> None:
        self.backup_banner.clear()
        selected = self.backups_table.selected_data()
        if not selected:
            self.backup_banner.show_message(
                "Selecciona primero un respaldo de la lista para restaurarlo.", "info"
            )
            return
        archive = Path(selected)
        confirmed = widgets.confirm(
            self,
            "Restaurar respaldo",
            f"Se reemplazarán la base de datos y las imágenes actuales por el contenido de "
            f"«{archive.name}». Antes de restaurar se guardará una copia de seguridad de la base "
            "actual y se reiniciará el servidor. ¿Deseas continuar?",
            "Restaurar respaldo",
            destructive=True,
        )
        if not confirmed:
            return

        was_running = self.server.is_running
        self.server.stop()
        try:
            pre_restore = restore_backup(self.settings, archive)
        except (BackupError, OSError) as exc:
            if was_running:
                self.server.start()
            self.refresh()
            self.backup_banner.show_message(f"No se pudo restaurar el respaldo: {exc}", "error")
            return

        started = self.server.start()
        self.refresh()
        if not started:
            self.backup_banner.show_message(
                "El respaldo se restauró, pero el servidor no pudo reiniciarse: "
                f"{self.server.last_error or 'error desconocido'}",
                "error",
            )
            return

        detail = f" Se guardó una copia previa en {pre_restore.name}." if pre_restore else ""
        self.backup_banner.show_message(
            f"Respaldo restaurado correctamente.{detail} Vuelve a iniciar sesión si es necesario.",
            "success",
        )
        if self.on_restored is not None:
            self.on_restored()

    # --------------------------------------------------------------- actividad
    def _refresh_logs(self) -> None:
        lines = RING_HANDLER.lines()
        text = "\n".join(lines[-200:]) if lines else "Sin actividad registrada todavía."
        if self.logs_view.toPlainText() != text:
            self.logs_view.setPlainText(text)
            self.logs_view.moveCursor(QTextCursor.MoveOperation.End)

    # ------------------------------------------------------------- acciones
    def _after_action(self, message: str | None = None, tone: str = "success") -> None:
        self._update_running_state(notify=False)
        self._refresh_logs()
        if message:
            self.banner.show_message(message, tone)
        if self.on_status_changed is not None:
            self.on_status_changed()

    def start_server(self) -> bool:
        self.banner.clear()
        self.server.last_error = None
        started = self.server.start()
        self._update_running_state(notify=False)
        if started:
            self._after_action("Servidor iniciado. La tienda ya está disponible en la red local.")
        else:
            message = self.server.last_error or "No se pudo iniciar el servidor."
            self.error_banner.show_message(message, "error")
            self.banner.show_message(message, "error")
            self._refresh_logs()
            if self.on_status_changed is not None:
                self.on_status_changed()
        return started

    def _start_server(self) -> None:
        self.start_server()

    def _stop_server(self) -> None:
        if not self.server.is_running:
            self._update_running_state(notify=False)
            return
        confirmed = widgets.confirm(
            self,
            "Detener servidor",
            "Si detienes el servidor, la tienda web y la app Android dejarán de responder hasta "
            "que lo inicies de nuevo. ¿Deseas continuar?",
            "Detener servidor",
            destructive=True,
        )
        if not confirmed:
            return
        self.server.stop()
        self._after_action("Servidor detenido. Puedes volver a iniciarlo cuando quieras.", "info")

    def _restart_server(self) -> None:
        self.banner.clear()
        self.server.last_error = None
        started = self.server.restart()
        self._update_running_state(notify=False)
        if started:
            self._after_action("Servidor reiniciado correctamente.")
        else:
            message = self.server.last_error or "No se pudo reiniciar el servidor."
            self.error_banner.show_message(message, "error")
            self.banner.show_message(message, "error")
            self._refresh_logs()
            if self.on_status_changed is not None:
                self.on_status_changed()
