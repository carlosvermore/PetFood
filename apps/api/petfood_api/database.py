"""Motor SQLite, sesiones y ejecucion de migraciones Alembic."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterator
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .config import PACKAGE_DIR, Settings


def fold_text(value: str | None) -> str:
    """Normaliza texto para busquedas insensibles a mayusculas y tildes."""
    if not value:
        return ""
    decomposed = unicodedata.normalize("NFKD", value)
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return without_marks.casefold()


def create_database_engine(settings: Settings) -> Engine:
    """Crea el engine SQLite con PRAGMAs adecuados para uso concurrente en LAN."""
    settings.ensure_directories()
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False, "timeout": 15},
        pool_pre_ping=True,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:  # type: ignore[no-untyped-def]
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA busy_timeout=15000")
        finally:
            cursor.close()

    @event.listens_for(engine, "connect")
    def _register_functions(dbapi_connection, _connection_record) -> None:  # type: ignore[no-untyped-def]
        dbapi_connection.create_function("petfood_fold", 1, fold_text, deterministic=True)

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    session = factory()
    try:
        yield session
    finally:
        session.close()


def run_migrations(settings: Settings) -> None:
    """Aplica las migraciones Alembic hasta head usando la configuracion dada."""
    settings.ensure_directories()
    config = Config()
    config.set_main_option("script_location", str(Path(PACKAGE_DIR) / "migrations"))
    config.set_main_option("sqlalchemy.url", settings.database_url)
    config.set_main_option("render_as_batch", "true")
    command.upgrade(config, "head")
