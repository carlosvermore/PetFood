"""Configuración del escritorio: rutas de datos, preferencias, red local y códigos QR."""

from __future__ import annotations

import ipaddress
import json
import os
import socket
from dataclasses import asdict, dataclass
from io import BytesIO
from pathlib import Path

from petfood_api.config import Settings, default_data_dir

APP_NAME = "PetFood Hub"
APP_VERSION = "1.0.0"
PREFS_FILENAME = "desktop.json"
DEFAULT_PORT = 8000
# El escritorio es el anfitrion del servidor en la red local (riesgo aceptado, ver ISO 27001).
DEFAULT_HOST = "0.0.0.0"  # nosec B104


@dataclass
class DesktopPreferences:
    """Preferencias persistentes del escritorio (se guardan en <data_dir>/desktop.json)."""

    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    auto_start_server: bool = True
    environment: str = "production"
    seed_demo_data: bool = True

    @classmethod
    def from_dict(cls, data: dict) -> DesktopPreferences:
        raw_host = data.get("host")
        host = raw_host.strip() if isinstance(raw_host, str) and raw_host.strip() else DEFAULT_HOST
        try:
            port = int(data.get("port") or DEFAULT_PORT)
        except (TypeError, ValueError):
            port = DEFAULT_PORT
        if not 1 <= port <= 65535:
            port = DEFAULT_PORT
        return cls(
            host=host,
            port=port,
            auto_start_server=bool(data.get("auto_start_server", True)),
            environment=str(data.get("environment") or "production"),
            seed_demo_data=bool(data.get("seed_demo_data", True)),
        )


def resolve_data_dir(override: str | Path | None = None) -> Path:
    """Orden de prioridad: override explícito, PETFOOD_DATA_DIR, directorio del sistema."""
    if override is not None:
        return Path(override).expanduser()
    env_value = os.getenv("PETFOOD_DATA_DIR")
    if env_value:
        return Path(env_value).expanduser()
    return default_data_dir()


def preferences_path(data_dir: Path) -> Path:
    return data_dir / PREFS_FILENAME


def load_preferences(data_dir: Path) -> DesktopPreferences:
    path = preferences_path(data_dir)
    if not path.is_file():
        return DesktopPreferences()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return DesktopPreferences()
        return DesktopPreferences.from_dict(raw)
    except (OSError, ValueError):
        return DesktopPreferences()


def save_preferences(data_dir: Path, prefs: DesktopPreferences) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    path = preferences_path(data_dir)
    path.write_text(json.dumps(asdict(prefs), ensure_ascii=False, indent=2), encoding="utf-8")


def build_settings(data_dir: Path, prefs: DesktopPreferences | None = None) -> Settings:
    """Construye la configuración de la API para el servidor embebido del escritorio."""
    prefs = prefs or load_preferences(data_dir)
    web_dir = None
    env_web = os.getenv("PETFOOD_WEB_DIR")
    if env_web:
        web_dir = Path(env_web)
    return Settings(
        data_dir=data_dir,
        host=prefs.host,
        port=prefs.port,
        environment=prefs.environment,
        seed_default_admin=False,
        seed_demo_data=prefs.seed_demo_data,
        web_dir=web_dir,
    )


def is_port_free(host: str, port: int) -> bool:
    """Comprueba si un puerto TCP puede enlazarse en el host indicado."""
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    with socket.socket(family, socket.SOCK_STREAM) as probe:
        try:
            probe.bind((host, port))
        except OSError:
            return False
    return True


def find_available_port(preferred: int, host: str = DEFAULT_HOST, attempts: int = 25) -> int:
    """Devuelve el primer puerto libre a partir de `preferred` (o uno efímero del sistema)."""
    for port in range(preferred, min(preferred + attempts, 65535) + 1):
        if is_port_free(host, port):
            return port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


def local_url(port: int = DEFAULT_PORT) -> str:
    return f"http://127.0.0.1:{port}"


def host_exposes_lan(host: str) -> bool:
    """True si el host escucha en todas las interfaces y puede recibir tráfico de la LAN."""
    return host.strip().lower() in {"0.0.0.0", "::", "[::]", "*"}


def _usable_ip(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    if (
        address.is_loopback
        or address.is_link_local
        or address.is_unspecified
        or address.is_multicast
    ):
        return False
    return not (isinstance(address, ipaddress.IPv4Address) and value.startswith("169.254."))


def local_ip_addresses() -> list[str]:
    """Obtiene las direcciones IPv4 de la red local, priorizando la interfaz de salida."""
    found: list[str] = []

    # 1) La IP de la interfaz usada para salir a la red (no envía paquetes UDP).
    for target in (("8.8.8.8", 80), ("1.1.1.1", 80)):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.settimeout(0.2)
                sock.connect(target)
                ip = sock.getsockname()[0]
        except OSError:
            continue
        if _usable_ip(ip) and ip not in found:
            found.append(ip)

    # 2) Todas las IPv4 resueltas por el nombre de host.
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = str(info[4][0])
            if _usable_ip(ip) and ip not in found:
                found.append(ip)
    except OSError:
        pass
    return found


def lan_urls(port: int = DEFAULT_PORT, addresses: list[str] | None = None) -> list[str]:
    ips = addresses if addresses is not None else local_ip_addresses()
    return [f"http://{ip}:{port}" for ip in ips]


def primary_lan_url(port: int = DEFAULT_PORT) -> str | None:
    urls = lan_urls(port)
    return urls[0] if urls else None


def qr_png_bytes(url: str) -> bytes:
    """Genera un código QR en PNG para compartir la URL de la tienda en la red local."""
    import qrcode  # importación diferida para acelerar el arranque de pruebas unitarias

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="#0b3b3e", back_color="#ffffff")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
