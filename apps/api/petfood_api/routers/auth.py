"""Autenticacion: registro, login, refresh, logout y perfil."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..audit import add_audit
from ..config import Settings
from ..deps import get_current_user, get_db, get_settings
from ..enums import Role
from ..errors import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    TooManyRequestsError,
    UnauthorizedError,
)
from ..models import RefreshToken, User, utcnow
from ..schemas import (
    ChangePasswordIn,
    LoginIn,
    LogoutIn,
    MessageOut,
    ProfileUpdateIn,
    RefreshIn,
    RegisterIn,
    TokenPair,
    UserOut,
)
from ..security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    password_needs_rehash,
    refresh_expiry,
    verify_password,
)
from ..throttle import LoginThrottle

router = APIRouter(prefix="/auth", tags=["Autenticacion"])

# Hash de relleno para reducir diferencias de tiempo cuando el correo no existe.
_DUMMY_HASH = hash_password(secrets.token_urlsafe(24))


def _issue_tokens(db: Session, user: User, settings: Settings) -> TokenPair:
    raw_refresh = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=refresh_expiry(settings),
        )
    )
    access = create_access_token(user.id, user.role.value, settings)
    return TokenPair(
        access_token=access,
        refresh_token=raw_refresh,
        expires_in=settings.access_token_minutes * 60,
        user=UserOut.model_validate(user),
    )


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "desconocido"


@router.post(
    "/register",
    response_model=TokenPair,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar cliente",
)
def register(
    payload: RegisterIn,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenPair:
    existing = db.scalar(select(User.id).where(func.lower(User.email) == payload.email))
    if existing is not None:
        raise ConflictError("Ya existe una cuenta con este correo electronico")
    user = User(
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=Role.CUSTOMER,
        is_active=True,
        last_login_at=utcnow(),
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:  # carrera entre dos registros simultaneos
        db.rollback()
        raise ConflictError("Ya existe una cuenta con este correo electronico") from exc
    tokens = _issue_tokens(db, user, settings)
    add_audit(db, actor=user, action="auth.registered", entity="user", entity_id=user.id)
    db.commit()
    return tokens


@router.post("/login", response_model=TokenPair, summary="Iniciar sesion")
def login(
    payload: LoginIn,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenPair:
    throttle: LoginThrottle = request.app.state.login_throttle
    key = f"{_client_ip(request)}:{payload.email}"
    retry_after = throttle.retry_after(key)
    if retry_after > 0:
        raise TooManyRequestsError(
            "Demasiados intentos fallidos. Intenta de nuevo mas tarde.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.scalar(select(User).where(func.lower(User.email) == payload.email))
    if user is None:
        verify_password(payload.password, _DUMMY_HASH)
        throttle.record_failure(key)
        raise UnauthorizedError("Correo o contrasena incorrectos")
    if not verify_password(payload.password, user.password_hash):
        throttle.record_failure(key)
        raise UnauthorizedError("Correo o contrasena incorrectos")
    if not user.is_active:
        throttle.record_failure(key)
        raise ForbiddenError("Tu cuenta esta desactivada. Contacta a la tienda.")

    throttle.reset(key)
    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)
    user.last_login_at = utcnow()
    tokens = _issue_tokens(db, user, settings)
    add_audit(db, actor=user, action="auth.login", entity="user", entity_id=user.id)
    db.commit()
    return tokens


@router.post("/refresh", response_model=TokenPair, summary="Renovar tokens de acceso")
def refresh_tokens(
    payload: RefreshIn, db: Session = Depends(get_db), settings: Settings = Depends(get_settings)
) -> TokenPair:
    token_hash = hash_token(payload.refresh_token)
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if stored is None:
        raise UnauthorizedError("Refresh token invalido")
    now = datetime.now(UTC)
    if stored.revoked_at is not None:
        # Reutilizacion de un token ya rotado: se revocan todas las sesiones del usuario.
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == stored.user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        db.commit()
        raise UnauthorizedError("Refresh token reutilizado; vuelve a iniciar sesion")
    if stored.expires_at <= now:
        raise UnauthorizedError("La sesion expiro; inicia sesion de nuevo")
    user = db.get(User, stored.user_id)
    if user is None or not user.is_active:
        raise ForbiddenError("La cuenta esta desactivada")
    stored.revoked_at = now
    tokens = _issue_tokens(db, user, settings)
    db.commit()
    return tokens


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Cerrar sesion")
def logout(payload: LogoutIn, db: Session = Depends(get_db)) -> Response:
    token_hash = hash_token(payload.refresh_token)
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if stored is not None and stored.revoked_at is None:
        stored.revoked_at = datetime.now(UTC)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserOut, summary="Perfil del usuario autenticado")
def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("/me", response_model=UserOut, summary="Actualizar perfil propio")
def update_me(
    payload: ProfileUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    fields = payload.model_dump(exclude_unset=True)
    if "name" in fields and fields["name"] is None:
        raise BadRequestError("El nombre no puede estar vacio")
    for field, value in fields.items():
        setattr(user, field, value)
    add_audit(db, actor=user, action="auth.profile_updated", entity="user", entity_id=user.id)
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.post("/change-password", response_model=MessageOut, summary="Cambiar contrasena propia")
def change_password(
    payload: ChangePasswordIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageOut:
    if not verify_password(payload.current_password, user.password_hash):
        raise BadRequestError("La contrasena actual no es correcta")
    if verify_password(payload.new_password, user.password_hash):
        raise BadRequestError("La nueva contrasena debe ser diferente a la actual")
    user.password_hash = hash_password(payload.new_password)
    now = datetime.now(UTC)
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    add_audit(db, actor=user, action="auth.password_changed", entity="user", entity_id=user.id)
    db.commit()
    return MessageOut(
        message=(
            "Contrasena actualizada. Las demas sesiones fueron cerradas; vuelve a iniciar sesion."
        )
    )
