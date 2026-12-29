"""Inicialización de la base local y creación del primer administrador (asistente inicial)."""

from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import contextmanager

from petfood_api.bootstrap import initialize_database
from petfood_api.config import Settings
from petfood_api.database import create_database_engine, create_session_factory, run_migrations
from petfood_api.enums import Role
from petfood_api.models import StoreConfig, User, utcnow
from petfood_api.schemas import validate_password_strength
from petfood_api.security import hash_password
from sqlalchemy import func, select
from sqlalchemy.orm import Session

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SetupError(Exception):
    """Error de validación del asistente de configuración inicial."""


@contextmanager
def open_session(settings: Settings) -> Iterator[Session]:
    engine = create_database_engine(settings)
    try:
        factory = create_session_factory(engine)
        session = factory()
        try:
            yield session
        finally:
            session.close()
    finally:
        engine.dispose()


def prepare_database(settings: Settings) -> None:
    """Aplica migraciones y datos semilla sin crear el administrador por defecto."""
    settings.ensure_directories()
    run_migrations(settings)
    engine = create_database_engine(settings)
    try:
        factory = create_session_factory(engine)
        # El administrador se crea en el asistente y los datos de demostracion se siembran
        # despues, cuando la API inicia con el administrador ya existente.
        initialize_database(factory, settings, create_default_admin=False, seed_demo_data=False)
    finally:
        engine.dispose()


def get_setup_state(settings: Settings) -> dict[str, object]:
    """Indica si ya existe un administrador y el nombre actual de la tienda."""
    with open_session(settings) as db:
        admin_count = int(
            db.scalar(
                select(func.count())
                .select_from(User)
                .where(User.role == Role.ADMIN, User.is_active.is_(True))
            )
            or 0
        )
        total_users = int(db.scalar(select(func.count()).select_from(User)) or 0)
        config = db.get(StoreConfig, 1)
        return {
            "has_admin": admin_count > 0,
            "admin_count": admin_count,
            "user_count": total_users,
            "store_name": config.store_name if config else "PetFood",
        }


def validate_setup_fields(
    *, name: str, email: str, password: str, confirm: str | None = None
) -> dict[str, str]:
    """Valida los datos del administrador inicial y devuelve errores por campo."""
    errors: dict[str, str] = {}
    if len(name.strip()) < 2:
        errors["name"] = "El nombre debe tener al menos 2 caracteres."
    if not EMAIL_PATTERN.match(email.strip()):
        errors["email"] = "Ingresa un correo electrónico válido."
    try:
        validate_password_strength(password)
    except ValueError as exc:
        errors["password"] = str(exc)
    if confirm is not None and password != confirm:
        errors["confirm"] = "Las contraseñas no coinciden."
    return errors


def create_first_admin(
    settings: Settings,
    *,
    name: str,
    email: str,
    password: str,
    store_name: str | None = None,
) -> dict[str, object]:
    """Crea el administrador inicial si aún no existe ninguno y actualiza el nombre de la tienda."""
    errors = validate_setup_fields(name=name, email=email, password=password)
    if errors:
        raise SetupError(next(iter(errors.values())))

    clean_email = email.strip().lower()
    with open_session(settings) as db:
        existing_admin = db.scalar(
            select(func.count())
            .select_from(User)
            .where(User.role == Role.ADMIN, User.is_active.is_(True))
        )
        if existing_admin:
            raise SetupError("Ya existe un administrador activo; inicia sesión con tu cuenta.")
        if db.scalar(select(User.id).where(func.lower(User.email) == clean_email)) is not None:
            raise SetupError("Ya existe un usuario con ese correo electrónico.")
        user = User(
            name=name.strip(),
            email=clean_email,
            phone=None,
            password_hash=hash_password(password),
            role=Role.ADMIN,
            is_active=True,
        )
        db.add(user)
        db.flush()
        config = db.get(StoreConfig, 1)
        if config is not None and store_name and store_name.strip():
            config.store_name = store_name.strip()[:120]
            config.updated_at = utcnow()
        db.commit()
        return {"id": user.id, "name": user.name, "email": user.email, "role": user.role.value}
