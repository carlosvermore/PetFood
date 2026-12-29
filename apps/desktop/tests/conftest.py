"""Configuración compartida de las pruebas de escritorio."""

from __future__ import annotations

import os
import socket
from pathlib import Path

import pytest

# Debe definirse antes de crear cualquier QApplication (pruebas sin monitor).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from petfood_api.config import Settings  # noqa: E402
from petfood_desktop.bootstrap import create_first_admin, prepare_database  # noqa: E402
from petfood_desktop.config import find_available_port  # noqa: E402


def _reserve_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture
def free_port() -> int:
    return _reserve_free_port()


@pytest.fixture
def desktop_data_dir(tmp_path: Path) -> Path:
    return tmp_path / "petfood-data"


@pytest.fixture
def desktop_settings(desktop_data_dir: Path, free_port: int) -> Settings:
    """Configuración con base migrada, catálogo semilla y un administrador de prueba."""
    settings = Settings(
        data_dir=desktop_data_dir,
        host="127.0.0.1",
        port=free_port,
        environment="test",
        seed_default_admin=False,
        seed_demo_data=False,
    )
    prepare_database(settings)
    create_first_admin(
        settings,
        name="Administradora Prueba",
        email="admin@petfood.com",
        password="Admin1234!",
        store_name="PetFood Pruebas",
    )
    return settings


@pytest.fixture
def uninitialized_settings(tmp_path: Path, free_port: int) -> Settings:
    """Configuración con base de datos preparada pero sin administrador (primera ejecución)."""
    settings = Settings(
        data_dir=tmp_path / "petfood-first-run",
        host="127.0.0.1",
        port=free_port,
        environment="test",
        seed_default_admin=False,
        seed_demo_data=False,
    )
    prepare_database(settings)
    return settings


@pytest.fixture
def running_server(desktop_settings: Settings):
    """Servidor API real en un puerto libre, detenido al finalizar la prueba."""
    from petfood_desktop.server import ApiServer

    server = ApiServer(desktop_settings)
    assert server.start(timeout=30), server.last_error
    try:
        yield server
    finally:
        server.stop()


@pytest.fixture
def desktop_api(running_server):
    """Cliente de escritorio autenticado contra el servidor de prueba."""
    from petfood_desktop.api_client import DesktopApi

    api = DesktopApi(running_server.local_base)
    api.login("admin@petfood.com", "Admin1234!")
    try:
        yield api
    finally:
        api.close()


__all__ = ["find_available_port"]
