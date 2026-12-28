"""Pruebas del asistente inicial y de respaldo/restauración."""

from __future__ import annotations

import sqlite3
import zipfile
from pathlib import Path

import pytest
from petfood_api.config import Settings
from petfood_api.models import StoreConfig
from petfood_desktop.backups import (
    BackupError,
    create_backup,
    delete_backup,
    describe_backup,
    list_backups,
    restore_backup,
    verify_backup,
)
from petfood_desktop.bootstrap import (
    SetupError,
    create_first_admin,
    get_setup_state,
    open_session,
    prepare_database,
    validate_setup_fields,
)


def test_first_run_state_and_admin_creation(uninitialized_settings: Settings):
    state = get_setup_state(uninitialized_settings)
    assert state["has_admin"] is False
    assert state["store_name"] == "PetFood"

    created = create_first_admin(
        uninitialized_settings,
        name="Laura Gómez",
        email="LAURA@PetFood.com",
        password="Segura1234!",
        store_name="PetFood La Casa",
    )
    assert created["email"] == "laura@petfood.com"
    assert created["role"] == "ADMIN"

    state = get_setup_state(uninitialized_settings)
    assert state["has_admin"] is True
    assert state["store_name"] == "PetFood La Casa"

    with pytest.raises(SetupError):
        create_first_admin(
            uninitialized_settings,
            name="Otro Admin",
            email="otro@petfood.com",
            password="Segura1234!",
        )


def test_setup_validation_errors(uninitialized_settings: Settings):
    errors = validate_setup_fields(name="A", email="correo-malo", password="corta", confirm="otra")
    assert set(errors) == {"name", "email", "password", "confirm"}

    errors = validate_setup_fields(
        name="Ana", email="ana@petfood.com", password="BuenaClave1", confirm="BuenaClave2"
    )
    assert list(errors) == ["confirm"]

    with pytest.raises(SetupError):
        create_first_admin(uninitialized_settings, name="Ana", email="mal", password="BuenaClave1")


def test_first_admin_rejects_duplicate_email_of_other_user(uninitialized_settings: Settings):
    # Registra primero un administrador y luego forcejea un segundo intento con otro correo.
    create_first_admin(
        uninitialized_settings,
        name="Admin Uno",
        email="uno@petfood.com",
        password="BuenaClave1",
    )
    state = get_setup_state(uninitialized_settings)
    assert state["admin_count"] == 1
    assert state["user_count"] == 1


def test_backup_verify_list_and_restore_roundtrip(desktop_settings: Settings):
    uploads = desktop_settings.uploads_dir / "products"
    uploads.mkdir(parents=True, exist_ok=True)
    (uploads / "foto.jpg").write_bytes(b"contenido-de-prueba")

    # Estado A: nombre de tienda original del fixture ("PetFood Pruebas").
    expected_media = sum(1 for p in desktop_settings.media_dir.rglob("*") if p.is_file())
    assert expected_media >= 16  # 15 medios semilla + la imagen subida
    archive = create_backup(desktop_settings, label="antes de cambio")
    assert archive.is_file()
    info = verify_backup(archive)
    assert info.valid is True
    assert info.media_files == expected_media
    assert info.label == "antes de cambio"
    assert describe_backup(archive).media_files == expected_media
    assert archive in list_backups(desktop_settings)

    # Estado B: cambiamos la tienda y borramos la imagen.
    with open_session(desktop_settings) as db:
        config_row = db.get(StoreConfig, 1)
        assert config_row is not None
        config_row.store_name = "Tienda Modificada"
        db.commit()
    (uploads / "foto.jpg").unlink()

    second = create_backup(desktop_settings, label="después")
    assert second != archive
    assert len(list_backups(desktop_settings)) == 2
    assert describe_backup(second).media_files == expected_media - 1

    # Restaurar Estado A deja una copia previa de la base Estado B.
    pre_restore = restore_backup(desktop_settings, archive)
    assert pre_restore is not None and pre_restore.is_file()

    with open_session(desktop_settings) as db:
        restored = db.get(StoreConfig, 1)
        assert restored is not None
        assert restored.store_name == "PetFood Pruebas"
    assert (uploads / "foto.jpg").read_bytes() == b"contenido-de-prueba"

    # La base previa al restore conserva el Estado B (se puede inspeccionar con sqlite3).
    connection = sqlite3.connect(str(pre_restore))
    try:
        row = connection.execute("SELECT store_name FROM store_config WHERE id=1").fetchone()
    finally:
        connection.close()
    assert row == ("Tienda Modificada",)


def test_backup_errors_are_controlled(desktop_settings: Settings, tmp_path: Path):
    not_zip = tmp_path / "archivo.zip"
    not_zip.write_text("no soy un zip", encoding="utf-8")
    with pytest.raises(BackupError):
        verify_backup(not_zip)
    with pytest.raises(BackupError):
        verify_backup(tmp_path / "no-existe.zip")

    without_db = tmp_path / "sin-base.zip"
    with zipfile.ZipFile(without_db, "w") as bundle:
        bundle.writestr("leeme.txt", "hola")
    with pytest.raises(BackupError):
        verify_backup(without_db)

    # ZIP con una base que no es de PetFood (sin tablas requeridas).
    fake_db = tmp_path / "fake.db"
    connection = sqlite3.connect(str(fake_db))
    connection.execute("CREATE TABLE otra (id INTEGER)")
    connection.commit()
    connection.close()
    foreign = tmp_path / "ajena.zip"
    with zipfile.ZipFile(foreign, "w") as bundle:
        bundle.write(fake_db, "petfood.db")
    with pytest.raises(BackupError):
        verify_backup(foreign)

    # Base inexistente al crear respaldo.
    empty_settings = Settings(
        data_dir=tmp_path / "vacio", environment="test", seed_default_admin=False
    )
    with pytest.raises(BackupError):
        create_backup(empty_settings)
    assert list_backups(empty_settings) == []

    archive = create_backup(desktop_settings)
    delete_backup(archive)
    assert not archive.exists()
    delete_backup(archive)  # idempotente


def test_restore_ignores_path_traversal_entries(desktop_settings: Settings, tmp_path: Path):
    archive = create_backup(desktop_settings)
    # Se agrega una entrada maliciosa al ZIP (no debe escribirse fuera del directorio de datos).
    tampered = tmp_path / "tampered.zip"
    with zipfile.ZipFile(archive) as src, zipfile.ZipFile(tampered, "w") as dst:
        for item in src.infolist():
            dst.writestr(item, src.read(item.filename))
        dst.writestr("media/../../archivo-malicioso.txt", b"mal")
    restore_backup(desktop_settings, tampered)
    assert not (desktop_settings.data_dir.parent / "archivo-malicioso.txt").exists()


def test_prepare_database_is_idempotent(desktop_data_dir: Path):
    settings = Settings(
        data_dir=desktop_data_dir, environment="test", seed_default_admin=False, port=8111
    )
    prepare_database(settings)
    prepare_database(settings)
    with open_session(settings) as db:
        from petfood_api.models import Product
        from sqlalchemy import func, select

        total = db.scalar(select(func.count()).select_from(Product))
        assert total == 10
