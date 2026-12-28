"""Dependencias reutilizables de FastAPI (sesion, settings, autenticacion y roles)."""

from __future__ import annotations

from collections.abc import Callable, Iterator

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import Settings
from .enums import Role
from .errors import ForbiddenError, UnauthorizedError
from .models import User
from .security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False, description="Token JWT de acceso")


def get_db(request: Request) -> Iterator[Session]:
    session_factory = request.app.state.session_factory
    db: Session = session_factory()
    try:
        yield db
    finally:
        db.close()


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Se requiere un token de acceso")
    try:
        payload = decode_access_token(credentials.credentials, settings)
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("La sesion expiro; inicia sesion de nuevo") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Token de acceso invalido") from exc

    if payload.get("type") != "access":
        raise UnauthorizedError("Tipo de token invalido")

    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise UnauthorizedError("Token de acceso invalido") from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("Usuario inexistente o inactivo")
    request.state.user_id = user.id
    return user


def require_roles(*roles: Role) -> Callable[[User], User]:
    allowed = set(roles)

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise ForbiddenError("No tienes permisos para realizar esta accion")
        return user

    return dependency


require_staff = require_roles(Role.ADMIN, Role.STAFF)
require_admin = require_roles(Role.ADMIN)
