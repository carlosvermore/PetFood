"""Configuracion de la aplicacion mediante variables de entorno PETFOOD_*."""

from __future__ import annotations

import os
import secrets
from functools import cached_property
from pathlib import Path

from pydantic import Field, PrivateAttr
from pydantic_settings import BaseSettings, SettingsConfigDict

PACKAGE_DIR = Path(__file__).resolve().parent


def default_data_dir() -> Path:
    """Directorio de datos por defecto, dependiente del sistema operativo."""
    if os.name == "nt":
        base = Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "PetFood"
    base = Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "petfood"


class Settings(BaseSettings):
    """Parametros de ejecucion. Se pueden sobrescribir con PETFOOD_<CAMPO>."""

    model_config = SettingsConfigDict(
        env_prefix="PETFOOD_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "PetFood API"
    version: str = "1.0.0"
    environment: str = "development"
    data_dir: Path = Field(default_factory=default_data_dir)
    # Enlaza a todas las interfaces para permitir el acceso desde la red local (riesgo aceptado
    # y documentado en docs/iso/iso-27001.md: la API se usa en una LAN de confianza).
    host: str = "0.0.0.0"  # nosec B104
    port: int = 8000

    jwt_secret: str = ""
    access_token_minutes: int = 30
    refresh_token_days: int = 14

    seed_default_admin: bool = True
    # Datos de demostracion (clientes, empleado, pedidos y movimientos) en bases nuevas.
    # Desactivar con PETFOOD_SEED_DEMO_DATA=false en una tienda real.
    seed_demo_data: bool = True
    default_admin_name: str = "Administrador PetFood"
    default_admin_email: str = "admin@petfood.com"
    default_admin_password: str = "Admin1234!"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_bytes: int = 2 * 1024 * 1024

    login_max_attempts: int = 5
    login_lock_seconds: int = 300

    web_dir: Path | None = None
    seed_media_dir: Path | None = None

    _resolved_secret: str | None = PrivateAttr(default=None)

    @property
    def database_path(self) -> Path:
        return self.data_dir / "petfood.db"

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_path.as_posix()}"

    @property
    def media_dir(self) -> Path:
        return self.data_dir / "media"

    @property
    def uploads_dir(self) -> Path:
        return self.media_dir / "uploads"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def log_dir(self) -> Path:
        return self.data_dir / "logs"

    @cached_property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_seed_media_dir(self) -> Path:
        return self.seed_media_dir or PACKAGE_DIR / "assets" / "seed_media"

    @property
    def resolved_web_dir(self) -> Path | None:
        if self.web_dir is not None:
            return self.web_dir if (self.web_dir / "index.html").is_file() else None
        candidate = PACKAGE_DIR / "static" / "web"
        return candidate if (candidate / "index.html").is_file() else None

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}

    def ensure_directories(self) -> None:
        for directory in (
            self.data_dir,
            self.media_dir,
            self.uploads_dir,
            self.backup_dir,
            self.log_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    def signing_key(self) -> str:
        """Devuelve el secreto JWT; si no se configuro, lo genera y persiste."""
        if self.jwt_secret:
            return self.jwt_secret
        if self._resolved_secret:
            return self._resolved_secret
        self.ensure_directories()
        secret_file = self.data_dir / ".jwt_secret"
        if secret_file.is_file():
            value = secret_file.read_text(encoding="utf-8").strip()
        else:
            value = secrets.token_urlsafe(48)
            secret_file.write_text(value, encoding="utf-8")
        self._resolved_secret = value
        return value
