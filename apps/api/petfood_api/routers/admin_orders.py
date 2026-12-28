"""Administracion de pedidos, clientes y usuarios internos."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import case, func, or_, select, update
from sqlalchemy.orm import Session

from ..audit import add_audit
from ..database import fold_text
from ..deps import get_db, require_admin, require_staff
from ..enums import OrderStatus, PaymentStatus, Role
from ..errors import BadRequestError, ConflictError, NotFoundError
from ..models import Order, RefreshToken, User
from ..schemas import (
    CustomerOut,
    OrderOut,
    OrderPaymentIn,
    OrderStatusUpdateIn,
    UserCreate,
    UserOut,
    UserUpdate,
)
from ..security import hash_password
from ..services.orders import (
    load_order,
    mark_order_paid,
    order_load_options,
    transition_order,
)

router = APIRouter(prefix="/admin", tags=["Administracion - Pedidos y usuarios"])


# ---------------------------------------------------------------------------
# Pedidos
# ---------------------------------------------------------------------------


@router.get("/orders", response_model=list[OrderOut], summary="Listar pedidos")
def admin_orders(
    status_filter: OrderStatus | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=100, ge=1, le=200),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[Order]:
    stmt = (
        select(Order)
        .join(Order.customer)
        .options(*order_load_options())
        .order_by(Order.created_at.desc(), Order.id.desc())
        .limit(limit)
    )
    if status_filter is not None:
        stmt = stmt.where(Order.status == status_filter)
    if q and q.strip():
        term = f"%{fold_text(q.strip())}%"
        stmt = stmt.where(
            or_(
                func.petfood_fold(Order.code).like(term),
                func.petfood_fold(User.name).like(term),
                func.petfood_fold(User.email).like(term),
            )
        )
    return list(db.scalars(stmt).unique().all())


@router.get("/orders/{order_id}", response_model=OrderOut, summary="Detalle de pedido")
def admin_order_detail(
    order_id: int,
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> Order:
    return load_order(db, order_id)


@router.post(
    "/orders/{order_id}/status", response_model=OrderOut, summary="Cambiar estado del pedido"
)
def admin_order_status(
    order_id: int,
    payload: OrderStatusUpdateIn,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> Order:
    order = load_order(db, order_id)
    return transition_order(db, order, payload.status, actor, payload.note)


@router.post(
    "/orders/{order_id}/payment", response_model=OrderOut, summary="Marcar pedido como pagado"
)
def admin_order_payment(
    order_id: int,
    payload: OrderPaymentIn | None = None,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> Order:
    return mark_order_paid(db, order_id, actor, payload.note if payload else None)


# ---------------------------------------------------------------------------
# Clientes
# ---------------------------------------------------------------------------


@router.get("/customers", response_model=list[CustomerOut], summary="Listar clientes")
def admin_customers(
    q: str | None = Query(default=None, max_length=120),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[CustomerOut]:
    stmt = (
        select(User)
        .where(User.role == Role.CUSTOMER)
        .order_by(User.created_at.desc(), User.id.desc())
    )
    if q and q.strip():
        term = f"%{fold_text(q.strip())}%"
        stmt = stmt.where(
            or_(
                func.petfood_fold(User.name).like(term),
                func.petfood_fold(User.email).like(term),
                func.petfood_fold(User.phone).like(term),
            )
        )
    customers = list(db.scalars(stmt).all())
    if not customers:
        return []
    customer_ids = [customer.id for customer in customers]
    stats_rows = db.execute(
        select(
            Order.customer_id,
            func.count(Order.id),
            func.coalesce(
                func.sum(
                    case((Order.payment_status == PaymentStatus.PAID, Order.total_cents), else_=0)
                ),
                0,
            ),
        )
        .where(Order.customer_id.in_(customer_ids))
        .group_by(Order.customer_id)
    ).all()
    stats = {int(cid): (int(count), int(total)) for cid, count, total in stats_rows}
    result: list[CustomerOut] = []
    for customer in customers:
        count, total = stats.get(customer.id, (0, 0))
        customer.order_count = count
        customer.total_spent_cents = total
        result.append(CustomerOut.model_validate(customer))
    return result


# ---------------------------------------------------------------------------
# Usuarios internos (solo ADMIN)
# ---------------------------------------------------------------------------


@router.get("/users", response_model=list[UserOut], summary="Listar usuarios")
def admin_users(
    role: Role | None = Query(default=None),
    q: str | None = Query(default=None, max_length=120),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[User]:
    stmt = select(User).order_by(User.created_at.desc(), User.id.desc())
    if role is not None:
        stmt = stmt.where(User.role == role)
    if q and q.strip():
        term = f"%{fold_text(q.strip())}%"
        stmt = stmt.where(
            or_(
                func.petfood_fold(User.name).like(term),
                func.petfood_fold(User.email).like(term),
            )
        )
    return list(db.scalars(stmt).all())


@router.post(
    "/users",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear usuario",
)
def admin_create_user(
    payload: UserCreate,
    actor: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    if db.scalar(select(User.id).where(func.lower(User.email) == payload.email)) is not None:
        raise ConflictError("Ya existe un usuario con ese correo electronico")
    user = User(
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    add_audit(
        db,
        actor=actor,
        action="user.created",
        entity="user",
        entity_id=user.id,
        detail={"email": user.email, "role": user.role.value},
    )
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}", response_model=UserOut, summary="Actualizar usuario")
def admin_update_user(
    user_id: int,
    payload: UserUpdate,
    actor: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    target = db.get(User, user_id)
    if target is None:
        raise NotFoundError("Usuario no encontrado")
    fields = payload.model_dump(exclude_unset=True)
    for field in ("name", "role", "is_active", "new_password"):
        if field in fields and fields[field] is None:
            raise BadRequestError(f"El campo {field} no puede ser nulo")

    new_role: Role | None = fields.get("role")
    deactivating = fields.get("is_active") is False
    if target.id == actor.id and (
        deactivating or (new_role is not None and new_role != target.role)
    ):
        raise BadRequestError("No puedes cambiar tu propio rol ni desactivar tu cuenta")

    losing_admin = (
        target.role == Role.ADMIN
        and target.is_active
        and (deactivating or (new_role is not None and new_role != Role.ADMIN))
    )
    if losing_admin:
        other_admins = db.scalar(
            select(func.count())
            .select_from(User)
            .where(User.role == Role.ADMIN, User.is_active.is_(True), User.id != target.id)
        )
        if not other_admins:
            raise ConflictError("Debe existir al menos un administrador activo")

    for field in ("name", "phone", "role", "is_active"):
        if field in fields:
            setattr(target, field, fields[field])

    now = datetime.now(UTC)
    if "new_password" in fields:
        target.password_hash = hash_password(fields["new_password"])
    if "new_password" in fields or deactivating:
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == target.id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
    target.updated_at = now
    add_audit(
        db,
        actor=actor,
        action="user.updated",
        entity="user",
        entity_id=target.id,
        detail={
            "fields": sorted(k for k in fields if k != "new_password")
            + (["password"] if "new_password" in fields else [])
        },
    )
    db.commit()
    db.refresh(target)
    return target
