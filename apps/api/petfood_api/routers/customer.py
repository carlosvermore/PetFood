"""Endpoints del cliente autenticado: direcciones, favoritos y pedidos propios."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ..audit import add_audit
from ..config import Settings
from ..deps import get_current_user, get_db, get_settings
from ..errors import BadRequestError, NotFoundError
from ..models import Address, Category, Favorite, Order, Product, User, utcnow
from ..schemas import (
    AddressCreate,
    AddressOut,
    AddressUpdate,
    OrderCancelIn,
    OrderCreate,
    OrderOut,
    ProductOut,
)
from ..services.catalog import list_favorites
from ..services.orders import (
    cancel_order_by_customer,
    create_order,
    load_order_for_customer,
    order_load_options,
)

router = APIRouter(tags=["Cliente"])


# ---------------------------------------------------------------------------
# Direcciones
# ---------------------------------------------------------------------------


def _get_owned_address(db: Session, address_id: int, user_id: int) -> Address:
    address = db.scalar(select(Address).where(Address.id == address_id, Address.user_id == user_id))
    if address is None:
        raise NotFoundError("Direccion no encontrada")
    return address


def _clear_other_defaults(db: Session, user_id: int, keep_id: int) -> None:
    db.execute(
        update(Address)
        .where(Address.user_id == user_id, Address.id != keep_id, Address.is_default.is_(True))
        .values(is_default=False)
    )


@router.get("/addresses", response_model=list[AddressOut], summary="Listar direcciones propias")
def list_addresses(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[Address]:
    return list(
        db.scalars(
            select(Address)
            .where(Address.user_id == user.id)
            .order_by(Address.is_default.desc(), Address.id.desc())
        ).all()
    )


@router.post(
    "/addresses",
    response_model=AddressOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear direccion",
)
def create_address(
    payload: AddressCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Address:
    count = db.scalar(select(func.count()).select_from(Address).where(Address.user_id == user.id))
    make_default = payload.is_default or not count
    address = Address(
        user_id=user.id,
        label=payload.label,
        recipient_name=payload.recipient_name,
        phone=payload.phone,
        line1=payload.line1,
        city=payload.city,
        notes=payload.notes,
        is_default=make_default,
    )
    db.add(address)
    db.flush()
    if make_default:
        _clear_other_defaults(db, user.id, address.id)
    add_audit(db, actor=user, action="address.created", entity="address", entity_id=address.id)
    db.commit()
    db.refresh(address)
    return address


@router.patch("/addresses/{address_id}", response_model=AddressOut, summary="Actualizar direccion")
def update_address(
    address_id: int,
    payload: AddressUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Address:
    address = _get_owned_address(db, address_id, user.id)
    fields = payload.model_dump(exclude_unset=True)
    non_nullable = {"label", "recipient_name", "phone", "line1", "city", "is_default"}
    for field, value in fields.items():
        if field in non_nullable and value is None:
            raise BadRequestError(f"El campo {field} no puede ser nulo")
        setattr(address, field, value)
    if payload.is_default is True:
        _clear_other_defaults(db, user.id, address.id)
    address.updated_at = utcnow()
    add_audit(db, actor=user, action="address.updated", entity="address", entity_id=address.id)
    db.commit()
    db.refresh(address)
    return address


@router.delete(
    "/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar direccion"
)
def delete_address(
    address_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    address = _get_owned_address(db, address_id, user.id)
    was_default = address.is_default
    db.delete(address)
    db.flush()
    if was_default:
        replacement = db.scalar(
            select(Address).where(Address.user_id == user.id).order_by(Address.id.desc()).limit(1)
        )
        if replacement is not None:
            replacement.is_default = True
    add_audit(db, actor=user, action="address.deleted", entity="address", entity_id=address_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Favoritos
# ---------------------------------------------------------------------------


@router.get("/favorites", response_model=list[ProductOut], summary="Productos favoritos")
def get_favorites(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[ProductOut]:
    return list_favorites(db, user.id)


@router.post(
    "/favorites/{product_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Agregar favorito"
)
def add_favorite(
    product_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    exists = db.scalar(
        select(Product.id).where(
            Product.id == product_id,
            Product.is_active.is_(True),
            Product.category.has(Category.is_active.is_(True)),
        )
    )
    if exists is None:
        raise NotFoundError("Producto no encontrado")
    if db.get(Favorite, (user.id, product_id)) is None:
        db.add(Favorite(user_id=user.id, product_id=product_id))
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/favorites/{product_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Quitar favorito"
)
def remove_favorite(
    product_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    favorite = db.get(Favorite, (user.id, product_id))
    if favorite is not None:
        db.delete(favorite)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Pedidos del cliente
# ---------------------------------------------------------------------------


@router.post(
    "/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED, summary="Crear pedido"
)
def create_my_order(
    payload: OrderCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Order:
    return create_order(db, user, payload, settings)


@router.get("/orders", response_model=list[OrderOut], summary="Mis pedidos")
def list_my_orders(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[Order]:
    return list(
        db.scalars(
            select(Order)
            .where(Order.customer_id == user.id)
            .options(*order_load_options())
            .order_by(Order.created_at.desc(), Order.id.desc())
        ).all()
    )


@router.get("/orders/{order_id}", response_model=OrderOut, summary="Detalle de mi pedido")
def get_my_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Order:
    return load_order_for_customer(db, order_id, user.id)


@router.post(
    "/orders/{order_id}/cancel", response_model=OrderOut, summary="Cancelar pedido pendiente"
)
def cancel_my_order(
    order_id: int,
    payload: OrderCancelIn | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Order:
    return cancel_order_by_customer(db, order_id, user, payload.reason if payload else None)
