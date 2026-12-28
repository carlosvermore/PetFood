"""Respaldos y restauración de la base de datos SQLite y los medios subidos."""

from __future__ import annotations

import json
import shutil
import sqlite3
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from petfood_api.config import Settings

from . import __version__

BACKUP_PREFIX = "petfood-backup-"
DB_MEMBER = "petfood.db"
META_MEMBER = "backup.json"
REQUIRED_TABLES = {"users", "orders", "products", "store_config"}


class BackupError(Exception):
    """Error controlado al crear, verificar o restaurar un respaldo."""


@dataclass(frozen=True)
class BackupInfo:
    path: Path
    created_at: str
    size_bytes: int
    media_files: int = 0
    label: str | None = None
    valid: bool = True
    message: str = ""


def _sqlite_snapshot(source: Path, target: Path) -> None:
    """Copia consistente de una base SQLite (incluye cambios aún en el WAL)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect(str(source))
    try:
        dst = sqlite3.connect(str(target))
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()


def _unique_archive_path(backup_dir: Path, stamp: str) -> Path:
    candidate = backup_dir / f"{BACKUP_PREFIX}{stamp}.zip"
    counter = 2
    while candidate.exists():
        candidate = backup_dir / f"{BACKUP_PREFIX}{stamp}-{counter}.zip"
        counter += 1
    return candidate


def create_backup(settings: Settings, *, label: str | None = None) -> Path:
    """Crea un archivo ZIP con la base de datos y los medios del directorio de datos."""
    settings.ensure_directories()
    db_path = settings.database_path
    if not db_path.is_file():
        raise BackupError("Todavía no existe una base de datos para respaldar.")

    now = datetime.now(UTC)
    archive = _unique_archive_path(settings.backup_dir, now.strftime("%Y%m%d-%H%M%S"))
    with tempfile.TemporaryDirectory(prefix="petfood-backup-") as tmp:
        snapshot = Path(tmp) / DB_MEMBER
        try:
            _sqlite_snapshot(db_path, snapshot)
        except sqlite3.Error as exc:
            raise BackupError(f"No se pudo leer la base de datos: {exc}") from exc

        metadata = {
            "app": "PetFood Hub",
            "version": __version__,
            "created_at": now.isoformat(timespec="seconds"),
            "label": (label or "").strip() or None,
        }
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            bundle.writestr(META_MEMBER, json.dumps(metadata, ensure_ascii=False, indent=2))
            bundle.write(snapshot, DB_MEMBER)
            media_dir = settings.media_dir
            if media_dir.is_dir():
                for path in sorted(media_dir.rglob("*")):
                    if path.is_file():
                        bundle.write(path, path.relative_to(settings.data_dir).as_posix())
    return archive


def _read_metadata(archive: zipfile.ZipFile) -> dict:
    try:
        raw = archive.read(META_MEMBER).decode("utf-8")
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except (KeyError, ValueError, OSError):
        return {}


def describe_backup(path: Path) -> BackupInfo:
    """Información básica de un respaldo sin extraer la base de datos."""
    stat = path.stat()
    created_at = datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat(timespec="seconds")
    media_files = 0
    label: str | None = None
    try:
        with zipfile.ZipFile(path) as archive:
            metadata = _read_metadata(archive)
            created_at = str(metadata.get("created_at") or created_at)
            label = metadata.get("label") if isinstance(metadata.get("label"), str) else None
            media_files = sum(
                1
                for name in archive.namelist()
                if name.startswith("media/") and not name.endswith("/")
            )
    except (zipfile.BadZipFile, OSError):
        pass
    return BackupInfo(
        path=path,
        created_at=created_at,
        size_bytes=stat.st_size,
        media_files=media_files,
        label=label,
    )


def verify_backup(path: Path) -> BackupInfo:
    """Comprueba que el ZIP contenga una base SQLite íntegra con las tablas de PetFood."""
    if not path.is_file():
        raise BackupError("El archivo de respaldo no existe.")
    if not zipfile.is_zipfile(path):
        raise BackupError("El archivo no es un respaldo ZIP válido.")
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            if DB_MEMBER not in names:
                raise BackupError("El respaldo no contiene la base de datos petfood.db.")
            metadata = _read_metadata(archive)
            with tempfile.TemporaryDirectory(prefix="petfood-verify-") as tmp:
                extracted = Path(tmp) / DB_MEMBER
                with archive.open(DB_MEMBER) as source, extracted.open("wb") as target:
                    shutil.copyfileobj(source, target)
                connection = sqlite3.connect(str(extracted))
                try:
                    result = connection.execute("PRAGMA integrity_check").fetchone()
                    if not result or result[0] != "ok":
                        raise BackupError("La base de datos del respaldo está dañada.")
                    tables = {
                        row[0]
                        for row in connection.execute(
                            "SELECT name FROM sqlite_master WHERE type='table'"
                        ).fetchall()
                    }
                finally:
                    connection.close()
            missing = REQUIRED_TABLES - tables
            if missing:
                raise BackupError(
                    "El respaldo no corresponde a una base de PetFood (faltan tablas: "
                    + ", ".join(sorted(missing))
                    + ")."
                )
            media_files = sum(
                1 for name in names if name.startswith("media/") and not name.endswith("/")
            )
    except zipfile.BadZipFile as exc:
        raise BackupError("El archivo no es un respaldo ZIP válido.") from exc

    stat = path.stat()
    created_at = str(
        metadata.get("created_at") or datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat()
    )
    label = metadata.get("label") if isinstance(metadata.get("label"), str) else None
    return BackupInfo(
        path=path,
        created_at=created_at,
        size_bytes=stat.st_size,
        media_files=media_files,
        label=label,
    )


def list_backups(settings: Settings) -> list[Path]:
    """Lista los respaldos disponibles, del más reciente al más antiguo."""
    if not settings.backup_dir.is_dir():
        return []
    files = [p for p in settings.backup_dir.glob(f"{BACKUP_PREFIX}*.zip") if p.is_file()]
    return sorted(files, key=lambda item: (item.stat().st_mtime, item.name), reverse=True)


def delete_backup(path: Path) -> None:
    path.unlink(missing_ok=True)


def restore_backup(settings: Settings, archive_path: Path) -> Path | None:
    """Restaura un respaldo sobre el directorio de datos.

    El llamador debe detener el servidor API antes de invocar esta función. Se toma
    una copia de seguridad de la base actual antes de reemplazarla y se devuelve la ruta.
    """
    verify_backup(archive_path)
    settings.ensure_directories()
    data_dir = settings.data_dir.resolve()
    db_path = settings.database_path

    pre_restore: Path | None = None
    if db_path.is_file():
        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        pre_restore = settings.backup_dir / f"petfood-pre-restore-{stamp}.db"
        counter = 2
        while pre_restore.exists():
            pre_restore = settings.backup_dir / f"petfood-pre-restore-{stamp}-{counter}.db"
            counter += 1
        try:
            _sqlite_snapshot(db_path, pre_restore)
        except sqlite3.Error as exc:
            raise BackupError(f"No se pudo respaldar la base actual: {exc}") from exc

    with tempfile.TemporaryDirectory(prefix="petfood-restore-") as tmp:
        staging = Path(tmp) / DB_MEMBER
        with zipfile.ZipFile(archive_path) as archive:
            with archive.open(DB_MEMBER) as source, staging.open("wb") as target:
                shutil.copyfileobj(source, target)

            for member in archive.infolist():
                name = member.filename
                if member.is_dir() or not name.startswith("media/"):
                    continue
                candidate = (data_dir / name).resolve()
                try:
                    candidate.relative_to(data_dir)
                except ValueError:
                    continue  # entrada maliciosa (path traversal): se ignora
                candidate.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as source, candidate.open("wb") as target:
                    shutil.copyfileobj(source, target)

        # Reemplazo atómico de la base; se eliminan WAL/SHM de la base anterior.
        for suffix in ("-wal", "-shm"):
            stale = Path(str(db_path) + suffix)
            if stale.exists():
                stale.unlink()
        replacement = db_path.with_suffix(".restore.tmp")
        shutil.copyfile(staging, replacement)
        replacement.replace(db_path)

    return pre_restore
