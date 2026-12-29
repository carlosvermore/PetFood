"""Servidor API embebido (uvicorn en un hilo) y registro de eventos en memoria."""

from __future__ import annotations

import logging
import threading
import time
from collections import deque
from pathlib import Path

import uvicorn
from petfood_api.config import Settings
from petfood_api.main import create_app

from .config import is_port_free

LOG_FORMAT = "%(asctime)s  %(levelname)s  %(message)s"
LOG_DATE_FORMAT = "%H:%M:%S"
LOG_LOGGER_NAMES = ("petfood", "uvicorn", "uvicorn.error")


class RingLogHandler(logging.Handler):
    """Guarda las últimas líneas de log para mostrarlas en el panel de servidor."""

    def __init__(self, capacity: int = 400) -> None:
        super().__init__()
        self.records: deque[str] = deque(maxlen=capacity)
        self._guard = threading.Lock()
        self.setFormatter(logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            line = self.format(record)
        except Exception:  # pragma: no cover - errores de formato
            self.handleError(record)
            return
        with self._guard:
            self.records.append(line)

    def lines(self) -> list[str]:
        with self._guard:
            return list(self.records)

    def clear(self) -> None:
        with self._guard:
            self.records.clear()


RING_HANDLER = RingLogHandler()


def setup_logging(settings: Settings) -> RingLogHandler:
    """Configura los loggers de PetFood/uvicorn con archivo rotativo simple y buffer en memoria."""
    settings.ensure_directories()
    log_file = settings.log_dir / "petfood.log"

    # Reemplaza los FileHandler previos (por si cambiaron los datos en pruebas o reinicios).
    previous: set[logging.FileHandler] = set()
    for name in LOG_LOGGER_NAMES:
        target = logging.getLogger(name)
        for handler in list(target.handlers):
            if isinstance(handler, logging.FileHandler):
                target.removeHandler(handler)
                previous.add(handler)
    for handler in previous:
        handler.close()

    file_handler: logging.FileHandler | None = None
    try:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT))
        file_handler.setLevel(logging.INFO)
    except OSError:  # pragma: no cover - disco de solo lectura
        file_handler = None

    for name in LOG_LOGGER_NAMES:
        target = logging.getLogger(name)
        is_uvicorn = name.startswith("uvicorn")
        target.setLevel(logging.WARNING if is_uvicorn else logging.INFO)
        RING_HANDLER.setLevel(logging.INFO)
        if not any(isinstance(handler, RingLogHandler) for handler in target.handlers):
            target.addHandler(RING_HANDLER)
        if file_handler is not None and file_handler not in target.handlers:
            target.addHandler(file_handler)
        # Evita que uvicorn/petfood dupliquen mensajes en la consola o en la raíz.
        target.propagate = False
    return RING_HANDLER


def close_logging() -> None:
    """Libera los archivos de log abiertos (útil antes de eliminar directorios temporales)."""
    for name in LOG_LOGGER_NAMES:
        logger = logging.getLogger(name)
        for handler in list(logger.handlers):
            if isinstance(handler, logging.FileHandler):
                logger.removeHandler(handler)
                handler.close()


class ApiServer:
    """Ejecuta la aplicación FastAPI con uvicorn en un hilo demonio controlable."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        setup_logging(settings)
        self.logger = logging.getLogger("petfood.desktop.server")
        self._thread: threading.Thread | None = None
        self._server: uvicorn.Server | None = None
        self._lock = threading.Lock()
        self.last_error: str | None = None

    @property
    def local_base(self) -> str:
        return f"http://127.0.0.1:{self.settings.port}"

    @property
    def is_running(self) -> bool:
        thread = self._thread
        server = self._server
        return bool(
            thread is not None
            and thread.is_alive()
            and server is not None
            and server.started
            and not server.should_exit
        )

    def _run(self, server: uvicorn.Server) -> None:
        try:
            server.run()
        except SystemExit as exc:  # uvicorn llama sys.exit(1) si no puede enlazar el puerto
            self.last_error = f"El servidor finalizó durante el arranque (código {exc.code})."
        except BaseException as exc:  # noqa: BLE001 - se reporta en la interfaz
            self.last_error = f"{type(exc).__name__}: {exc}"

    def start(self, timeout: float = 25.0) -> bool:
        with self._lock:
            if self.is_running:
                return True
            self._cleanup_finished_locked()
            self.last_error = None
            self.logger.info(
                "Iniciando servidor API en http://%s:%s",
                self.settings.host,
                self.settings.port,
            )

            try:
                config = uvicorn.Config(
                    app=create_app(self.settings),
                    host=self.settings.host,
                    port=self.settings.port,
                    log_level="warning",
                    access_log=False,
                    lifespan="on",
                    loop="asyncio",
                    # En el ejecutable sin consola sys.stdout/sys.stderr son None y el
                    # dictConfig de uvicorn falla al construir su formatter. Nuestro
                    # setup_logging ya configura los handlers de PetFood y uvicorn.
                    log_config=None,
                )
                server = uvicorn.Server(config)
                thread = threading.Thread(
                    target=self._run, args=(server,), name="petfood-api", daemon=True
                )
                self._server = server
                self._thread = thread
                thread.start()
            except Exception as exc:  # noqa: BLE001 - se informa en la interfaz y el log
                self.last_error = f"No se pudo iniciar el servidor: {type(exc).__name__}: {exc}"
                self.logger.exception("No se pudo preparar el servidor API")
                self._server = None
                self._thread = None
                return False

            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if server.started:
                    self.logger.info(
                        "Servidor API iniciado en http://%s:%s",
                        self.settings.host,
                        self.settings.port,
                    )
                    return True
                if not thread.is_alive():
                    break
                time.sleep(0.05)

            if server.started and thread.is_alive():
                return True

            # Falló el arranque: construir un mensaje claro y limpiar el hilo.
            if not is_port_free(self.settings.host, self.settings.port):
                self.last_error = (
                    f"El puerto {self.settings.port} ya está en uso. Cierra la otra aplicación "
                    "o cambia el puerto en la configuración del servidor."
                )
            elif not self.last_error:
                self.last_error = "El servidor no respondió a tiempo durante el arranque."
            server.should_exit = True
            if thread.is_alive():
                thread.join(timeout=5)
            self.logger.error("No se pudo iniciar el servidor: %s", self.last_error)
            self._server = None
            self._thread = None
            return False

    def _cleanup_finished_locked(self) -> None:
        if self._thread is not None and not self._thread.is_alive():
            self._thread = None
            self._server = None

    def stop(self, timeout: float = 12.0) -> None:
        with self._lock:
            server = self._server
            thread = self._thread
            if server is None or thread is None:
                self._server = None
                self._thread = None
                return
            server.should_exit = True
            thread.join(timeout=timeout)
            self._server = None
            self._thread = None
            if thread.is_alive():
                self.last_error = "El servidor tardó demasiado en detenerse."
                self.logger.warning(self.last_error)
            else:
                self.logger.info("Servidor API detenido.")

    def restart(self, timeout: float = 25.0) -> bool:
        self.stop()
        return self.start(timeout=timeout)

    def effective_port(self) -> int:
        return int(self.settings.port)

    def active_urls(self) -> dict[str, object]:
        """Resumen del estado del servidor para la interfaz."""
        return {
            "running": self.is_running,
            "local_url": f"{self.local_base}/",
            "host": self.settings.host,
            "port": self.settings.port,
            "data_dir": str(self.settings.data_dir),
            "log_file": str(Path(self.settings.log_dir) / "petfood.log"),
            "error": self.last_error,
        }
