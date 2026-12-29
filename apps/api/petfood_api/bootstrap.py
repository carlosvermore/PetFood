"""Inicializacion de base de datos: migraciones, datos semilla y administrador inicial."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from .config import Settings
from .database import create_database_engine, create_session_factory, run_migrations
from .enums import InventoryReason, Role
from .models import Category, InventoryMovement, Product, StoreConfig, User
from .security import hash_password

logger = logging.getLogger("petfood.bootstrap")

SEED_CATEGORIES: list[dict[str, Any]] = [
    {
        "name": "Perros",
        "slug": "perros",
        "icon": "🐶",
        "description": "Alimentos y premios para perros",
        "sort_order": 1,
    },
    {
        "name": "Gatos",
        "slug": "gatos",
        "icon": "🐱",
        "description": "Alimento, patés y snacks para gatos",
        "sort_order": 2,
    },
    {
        "name": "Peces",
        "slug": "peces",
        "icon": "🐠",
        "description": "Nutrición para peces ornamentales",
        "sort_order": 3,
    },
    {
        "name": "Aves",
        "slug": "aves",
        "icon": "🐦",
        "description": "Mezclas y alimentos para aves",
        "sort_order": 4,
    },
    {
        "name": "Roedores",
        "slug": "roedores",
        "icon": "🐹",
        "description": "Alimento para conejos, hamsters y cobayos",
        "sort_order": 5,
    },
]

SEED_PRODUCTS: list[dict[str, Any]] = [
    {
        "category": "perros",
        "name": "Alimento Premium Adulto Res 4 kg",
        "slug": "adulto-premium-res-4kg",
        "description": "Concentrado premium para perros adultos con proteína de res, omega 3 y 6. Fortalece músculos y mantiene un pelaje brillante.",
        "price_cents": 89900,
        "compare_at_price_cents": 109900,
        "stock": 24,
        "low_stock_threshold": 5,
        "image_url": "/media/seed/products/adulto-premium-res-4kg.jpg",
        "is_featured": True,
    },
    {
        "category": "perros",
        "name": "Alimento Cachorro Pollo y Arroz 2 kg",
        "slug": "cachorro-pollo-arroz-2kg",
        "description": "Fórmula completa para cachorros en crecimiento con pollo, arroz y DHA para un desarrollo sano.",
        "price_cents": 54900,
        "compare_at_price_cents": None,
        "stock": 18,
        "low_stock_threshold": 5,
        "image_url": "/media/seed/products/cachorro-pollo-arroz-2kg.jpg",
        "is_featured": True,
    },
    {
        "category": "gatos",
        "name": "Alimento Gato Adulto Salmón 3 kg",
        "slug": "gato-adulto-salmon-3kg",
        "description": "Alimento balanceado con salmón como primera fuente de proteína. Ideal para gatos adultos de todas las razas.",
        "price_cents": 76900,
        "compare_at_price_cents": 89900,
        "stock": 15,
        "low_stock_threshold": 5,
        "image_url": "/media/seed/products/gato-adulto-salmon-3kg.jpg",
        "is_featured": True,
    },
    {
        "category": "gatos",
        "name": "Alimento Gato Esterilizado Pollo 1.5 kg",
        "slug": "gato-esterilizado-pollo-1-5kg",
        "description": "Fórmula baja en grasa para gatos esterilizados; ayuda a controlar el peso y cuida las vías urinarias.",
        "price_cents": 48900,
        "compare_at_price_cents": None,
        "stock": 6,
        "low_stock_threshold": 8,
        "image_url": "/media/seed/products/gato-esterilizado-pollo-1-5kg.jpg",
        "is_featured": False,
    },
    {
        "category": "perros",
        "name": "Snacks Dentales para Perro 180 g",
        "slug": "snacks-dentales-perro-180g",
        "description": "Premios masticables con textura en cruz que ayudan a reducir el sarro y refrescan el aliento.",
        "price_cents": 16900,
        "compare_at_price_cents": None,
        "stock": 40,
        "low_stock_threshold": 8,
        "image_url": "/media/seed/products/snacks-dentales-perro-180g.jpg",
        "is_featured": True,
    },
    {
        "category": "gatos",
        "name": "Atún Liofilizado para Gatos 50 g",
        "slug": "atun-liofilizado-gatos-50g",
        "description": "Premio natural de atún liofilizado, rico en proteína y sin conservantes añadidos.",
        "price_cents": 12900,
        "compare_at_price_cents": 15900,
        "stock": 30,
        "low_stock_threshold": 6,
        "image_url": "/media/seed/products/atun-liofilizado-gatos-50g.jpg",
        "is_featured": False,
    },
    {
        "category": "peces",
        "name": "Alimento para Peces Tropicales 100 g",
        "slug": "alimento-peces-tropicales-100g",
        "description": "Escamas flotantes con espirulina y carotenoides para realzar el color de peces tropicales.",
        "price_cents": 14500,
        "compare_at_price_cents": None,
        "stock": 22,
        "low_stock_threshold": 5,
        "image_url": "/media/seed/products/alimento-peces-tropicales-100g.jpg",
        "is_featured": False,
    },
    {
        "category": "aves",
        "name": "Mezcla para Aves Cantoras 500 g",
        "slug": "mezcla-aves-cantoras-500g",
        "description": "Mezcla de semillas seleccionadas, mijo y avena para canarios y aves cantoras.",
        "price_cents": 18900,
        "compare_at_price_cents": None,
        "stock": 12,
        "low_stock_threshold": 4,
        "image_url": "/media/seed/products/mezcla-aves-cantoras-500g.jpg",
        "is_featured": True,
    },
    {
        "category": "roedores",
        "name": "Bloques Nutricionales para Roedores 400 g",
        "slug": "bloques-roedores-400g",
        "description": "Alimento en bloques prensados que ayuda al desgaste natural de los dientes de hamsters y cobayos.",
        "price_cents": 15900,
        "compare_at_price_cents": 18900,
        "stock": 14,
        "low_stock_threshold": 5,
        "image_url": "/media/seed/products/bloques-roedores-400g.jpg",
        "is_featured": False,
    },
    {
        "category": "gatos",
        "name": "Paté de Pavo para Gato 85 g",
        "slug": "pate-pavo-gato-85g",
        "description": "Paté suave y aromático de pavo, ideal como comida húmeda complementaria para gatos exigentes.",
        "price_cents": 4900,
        "compare_at_price_cents": 5900,
        "stock": 50,
        "low_stock_threshold": 10,
        "image_url": "/media/seed/products/pate-pavo-gato-85g.jpg",
        "is_featured": False,
    },
]


def copy_seed_media(settings: Settings) -> None:
    source: Path = settings.resolved_seed_media_dir
    if not source.is_dir():
        logger.warning("Directorio de medios semilla no encontrado: %s", source)
        return
    target = settings.media_dir / "seed"
    shutil.copytree(source, target, dirs_exist_ok=True)


def _ensure_default_admin(db: Session, settings: Settings) -> User | None:
    if db.scalar(select(func.count()).select_from(User)):
        return None
    admin = User(
        name=settings.default_admin_name,
        email=settings.default_admin_email.lower(),
        phone=None,
        password_hash=hash_password(settings.default_admin_password),
        role=Role.ADMIN,
        is_active=True,
    )
    db.add(admin)
    db.flush()
    logger.warning(
        "Administrador inicial creado con credenciales por defecto (%s). Cambia la contrasena.",
        admin.email,
    )
    return admin


def _seed_catalog(db: Session, admin: User | None) -> None:
    if db.scalar(select(func.count()).select_from(Category)):
        return
    categories: dict[str, Category] = {}
    for item in SEED_CATEGORIES:
        category = Category(
            name=item["name"],
            slug=item["slug"],
            icon=item["icon"],
            description=item["description"],
            sort_order=item["sort_order"],
            is_active=True,
        )
        db.add(category)
        categories[item["slug"]] = category
    db.flush()

    for item in SEED_PRODUCTS:
        product = Product(
            category_id=categories[item["category"]].id,
            name=item["name"],
            slug=item["slug"],
            description=item["description"],
            price_cents=item["price_cents"],
            compare_at_price_cents=item["compare_at_price_cents"],
            stock=item["stock"],
            low_stock_threshold=item["low_stock_threshold"],
            image_url=item["image_url"],
            is_active=True,
            is_featured=item["is_featured"],
        )
        db.add(product)
        db.flush()
        db.add(
            InventoryMovement(
                product_id=product.id,
                delta=product.stock,
                reason=InventoryReason.SEED,
                created_by=admin.id if admin is not None else None,
                note="Inventario inicial",
                stock_after=product.stock,
            )
        )


def seed_database(
    db: Session,
    settings: Settings,
    *,
    create_default_admin: bool = True,
    seed_demo_data: bool = False,
) -> None:
    """Crea configuracion, catalogo semilla, administrador inicial y datos de demostracion."""
    config = db.get(StoreConfig, 1)
    if config is None:
        config = StoreConfig(
            id=1,
            store_name="PetFood",
            tagline="Todo para consentir a tu mascota",
            phone="+57 300 123 4567",
            email="hola@petfood.com",
            address="Calle 10 # 20-30, Bogotá",
            currency="COP",
            currency_symbol="$",
            currency_decimals=0,
            locale="es-CO",
            delivery_fee_cents=5000,
            pickup_enabled=True,
            delivery_enabled=True,
            is_seeded=False,
        )
        db.add(config)
        db.flush()

    admin: User | None = None
    if create_default_admin:
        admin = _ensure_default_admin(db, settings)

    if not config.is_seeded:
        _seed_catalog(db, admin)
        config.is_seeded = True
    copy_seed_media(settings)
    db.commit()

    if seed_demo_data:
        from .demo import seed_demo_data as _seed_demo_data

        _seed_demo_data(db, settings)


def initialize_database(
    session_factory: sessionmaker[Session],
    settings: Settings,
    *,
    create_default_admin: bool = True,
    seed_demo_data: bool = False,
) -> None:
    with session_factory() as db:
        seed_database(
            db,
            settings,
            create_default_admin=create_default_admin,
            seed_demo_data=seed_demo_data,
        )


def bootstrap_database(settings: Settings, *, create_default_admin: bool = True) -> None:
    """Ejecuta migraciones y seed usando un engine propio (util para scripts y escritorio)."""
    settings.ensure_directories()
    run_migrations(settings)
    engine = create_database_engine(settings)
    try:
        factory = create_session_factory(engine)
        initialize_database(
            factory,
            settings,
            create_default_admin=create_default_admin,
            seed_demo_data=settings.seed_demo_data,
        )
    finally:
        engine.dispose()
