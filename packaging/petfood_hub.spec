# -*- mode: python ; coding: utf-8 -*-
"""Especificación de PyInstaller para PetFood Hub (Windows, modo carpeta)."""

from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent
API_PACKAGE = ROOT / "apps" / "api" / "petfood_api"

datas = [
    (str(API_PACKAGE / "migrations"), "petfood_api/migrations"),
    (str(API_PACKAGE / "assets"), "petfood_api/assets"),
    (str(API_PACKAGE / "static" / "web"), "petfood_api/static/web"),
    (str(ROOT / "scripts" / "configurar_firewall.ps1"), "scripts"),
]

hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("alembic")
    + [
        "petfood_api.main",
        "petfood_api.routers.auth",
        "petfood_api.routers.admin_catalog",
        "petfood_api.routers.admin_orders",
        "petfood_api.routers.admin_system",
        "petfood_api.routers.catalog",
        "petfood_api.routers.customer",
        "sqlalchemy.dialects.sqlite",
        "sqlalchemy.dialects.sqlite.pysqlite",
        "email_validator",
        "pydantic_settings",
        "multipart",
        "argon2",
        "jwt",
        "qrcode",
        "qrcode.image.pil",
        "httpx",
    ]
)

a = Analysis(
    [str(ROOT / "apps" / "desktop" / "launcher.py")],
    pathex=[str(ROOT / "apps" / "api"), str(ROOT / "apps" / "desktop")],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "pytest",
        "matplotlib",
        "numpy",
        "PySide6.QtWebEngineCore",
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.QtMultimedia",
        "PySide6.Qt3DCore",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PetFoodHub",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "packaging" / "petfood.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="PetFoodHub",
)
