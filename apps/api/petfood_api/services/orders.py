"""Servicio de pedidos: creacion atomica, maquina de estados y cancelacion."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from ..audit import add_audit
from ..config import Settings
from ..enums import (
    FulfillmentType,
    InventoryReason,
    OrderStatus,
    PaymentStatus,
)
from ..errors import BadRequestError, ConflictError, NotFoundError
from ..models import (
    Address,
    Category,
    InventoryMovement,
    Order,
    OrderItem,
    OrderStatusHistory,
    Product,
    StoreConfig,
    User,
    utcnow,
)
from ..schemas import OrderCreate

ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDING: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.PREPARING, OrderStatus.CANCELLED},
    OrderStatus.PREPARING: {OrderStatus.READY, OrderStatus.CANCELLED},
    OrderStatus.READY: {
        OrderStatus.OUT_FOR_DELIVERY,
        OrderStatus.DELIVERED,
        OrderStatus.CANCELLED,
    },
    OrderStatus.OUT_FOR_DELIVERY: {OrderStatus.DELIVERED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}

OPEN_STATUSES = {
    OrderStatus.PENDING,
    OrderStatus.CONFIRMED,
    OrderStatus.PREPARING,
    OrderStatus.READY,
    OrderStatus.OUT_FOR_DELIVERY,
}


def order_load_options():
    return (
        selectinload(Order.customer),
        selectinload(Order.items),
        selectinload(Order.history),
    )


def load_order(db: Session, order_id: int) -> Order:
    order = db.scalar(select(Order).where(Order.id == order_id).options(*order_load_options()))
    if order is None:
        raise NotFoundError("Pedido no encontrado")
    return order


def load_order_for_customer(db: Session, order_id: int, customer_id: int) -> Order:
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id, Order.customer_id == customer_id)
        .options(*order_load_options())
    )
    if order is None:
        raise NotFoundError("Pedido no encontrado")
    return order


def _next_order_code(db: Session, order_id: int, year: int) -> str:
    base = f"PF-{year}-{order_id:06d}"
    return base


def _decrement_stock(db: Session, product: Product, quantity: int) -> int:
    result = db.execute(
        update(Product)
        .where(Product.id == product.id, Product.stock >= quantity, Product.is_active.is_(True))
        .values(stock=Product.stock - quantity)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        available = db.scalar(select(Product.stock).where(Product.id == product.id)) or 0
        raise ConflictError(
            f"Stock insuficiente para {product.name}",
            details={"product_id": product.id, "available": available, "requested": quantity},
        )
    stock_after = db.scalar(select(Product.stock).where(Product.id == product.id))
    return int(stock_after if stock_after is not None else 0)


def _restore_stock_for_order(db: Session, order: Order, actor: User, note: str) -> None:
    for item in order.items:
        db.execute(
            update(Product)
            .where(Product.id == item.product_id)
            .values(stock=Product.stock + item.quantity)
            .execution_options(synchronize_session=False)
        )
        stock_after = db.scalar(select(Product.stock).where(Product.id == item.product_id))
        db.add(
            InventoryMovement(
                product_id=item.product_id,
                delta=item.quantity,
                reason=InventoryReason.ORDER_CANCELLED,
                order_id=order.id,
                created_by=actor.id,
                note=note,
                stock_after=int(stock_after if stock_after is not None else 0),
            )
        )


def create_order(db: Session, user: User, payload: OrderCreate, settings: Settings) -> Order:
    """Crea un pedido validando stock, precios y direccion de forma atomica."""
    if payload.fulfillment_type == FulfillmentType.DELIVERY and not settings_delivery_enabled(db):
        raise BadRequestError("La entrega a domicilio esta deshabilitada")
    if payload.fulfillment_type == FulfillmentType.PICKUP and not settings_pickup_enabled(db):
        raise BadRequestError("La recogida en tienda esta deshabilitada")

    # Idempotencia: si el cliente reintenta con el mismo client_order_id devolvemos el pedido.
    if payload.client_order_id:
        existing_id = db.scalar(
            select(Order.id).where(
                Order.customer_id == user.id, Order.client_order_id == payload.client_order_id
            )
        )
        if existing_id is not None:
            return load_order(db, existing_id)

    # Consolidar lineas repetidas y validar cantidades.
    quantities: dict[int, int] = {}
    for line in payload.items:
        merged = quantities.get(line.product_id, 0) + line.quantity
        if merged > 99:
            raise BadRequestError("La cantidad maxima por producto es 99 unidades")
        quantities[line.product_id] = merged

    products = list(
        db.scalars(
            select(Product).where(
                Product.id.in_(quantities.keys()),
                Product.is_active.is_(True),
                Product.category.has(Category.is_active.is_(True)),
            )
        ).all()
    )
    products_by_id = {product.id: product for product in products}
    if len(products_by_id) != len(quantities):
        missing = sorted(set(quantities) - set(products_by_id))
        raise BadRequestError(
            "Uno o mas productos no estan disponibles",
            details={"product_ids": missing},
        )

    address: Address | None = None
    if payload.fulfillment_type == FulfillmentType.DELIVERY:
        if payload.address_id is None:
            raise BadRequestError("Debes seleccionar una direccion de entrega")
        address = db.scalar(
            select(Address).where(Address.id == payload.address_id, Address.user_id == user.id)
        )
        if address is None:
            raise BadRequestError("La direccion de entrega no existe")

    config = db.get(StoreConfig, 1)
    delivery_fee = 0
    if payload.fulfillment_type == FulfillmentType.DELIVERY:
        delivery_fee = config.delivery_fee_cents if config is not None else 0

    now = datetime.now(UTC)
    order = Order(
        code=f"TMP-{uuid.uuid4().hex[:24]}",
        customer_id=user.id,
        status=OrderStatus.PENDING,
        fulfillment_type=payload.fulfillment_type,
        payment_method=payload.payment_method,
        payment_status=PaymentStatus.PENDING,
        subtotal_cents=0,
        delivery_fee_cents=delivery_fee,
        total_cents=0,
        notes=payload.notes,
        client_order_id=payload.client_order_id,
        created_at=now,
        updated_at=now,
    )
    if address is not None:
        order.address_recipient = address.recipient_name
        order.address_phone = address.phone
        order.address_line1 = address.line1
        order.address_city = address.city
        order.address_notes = address.notes
    db.add(order)
    db.flush()

    subtotal = 0
    for product_id, quantity in quantities.items():
        product = products_by_id[product_id]
        line_total = product.price_cents * quantity
        subtotal += line_total
        stock_after = _decrement_stock(db, product, quantity)
        order.items.append(
            OrderItem(
                product_id=product.id,
                product_name=product.name,
                unit_price_cents=product.price_cents,
                quantity=quantity,
                line_total_cents=line_total,
            )
        )
        db.add(
            InventoryMovement(
                product_id=product.id,
                delta=-quantity,
                reason=InventoryReason.ORDER_CREATED,
                order_id=order.id,
                created_by=user.id,
                note=f"Pedido {order.id}",
                stock_after=stock_after,
            )
        )

    order.subtotal_cents = subtotal
    order.total_cents = subtotal + delivery_fee
    order.code = _next_order_code(db, order.id, now.year)
    db.add(
        OrderStatusHistory(
            order_id=order.id,
            from_status=None,
            to_status=OrderStatus.PENDING,
            changed_by=user.id,
            note="Pedido creado",
            created_at=now,
        )
    )
    add_audit(
        db,
        actor=user,
        action="order.created",
        entity="order",
        entity_id=order.id,
        detail={"code": order.code, "total_cents": order.total_cents},
    )
    db.commit()
    return load_order(db, order.id)


def settings_delivery_enabled(db: Session) -> bool:
    config = db.get(StoreConfig, 1)
    return True if config is None else config.delivery_enabled


def settings_pickup_enabled(db: Session) -> bool:
    config = db.get(StoreConfig, 1)
    return True if config is None else config.pickup_enabled


def _validate_transition(order: Order, target: OrderStatus) -> None:
    if target == order.status:
        raise ConflictError(f"El pedido ya se encuentra en estado {order.status.value}")
    if target not in ALLOWED_TRANSITIONS[order.status]:
        raise ConflictError(
            f"Transicion no permitida de {order.status.value} a {target.value}",
            details={"from": order.status.value, "to": target.value},
        )
    if order.status == OrderStatus.READY:
        if (
            target == OrderStatus.OUT_FOR_DELIVERY
            and order.fulfillment_type != FulfillmentType.DELIVERY
        ):
            raise ConflictError("Solo los pedidos a domicilio pueden marcarse en camino")
        if target == OrderStatus.DELIVERED and order.fulfillment_type != FulfillmentType.PICKUP:
            raise ConflictError(
                "Un pedido a domicilio debe pasar por 'En camino' antes de entregarse"
            )


def transition_order(
    db: Session,
    order: Order,
    target: OrderStatus,
    actor: User,
    note: str | None = None,
) -> Order:
    _validate_transition(order, target)
    now = utcnow()
    previous = order.status

    if target == OrderStatus.CANCELLED:
        _restore_stock_for_order(db, order, actor, f"Cancelacion pedido {order.code}")
        order.cancelled_at = now
        order.cancellation_reason = note or "Cancelado por la tienda"
        if order.payment_status == PaymentStatus.PAID:
            order.payment_status = PaymentStatus.REFUNDED

    if target == OrderStatus.CONFIRMED:
        order.confirmed_at = now
    elif target == OrderStatus.READY:
        order.ready_at = now
    elif target == OrderStatus.DELIVERED:
        order.delivered_at = now
        if order.payment_status == PaymentStatus.PENDING:
            order.payment_status = PaymentStatus.PAID

    order.status = target
    order.updated_at = now
    db.add(
        OrderStatusHistory(
            order_id=order.id,
            from_status=previous,
            to_status=target,
            changed_by=actor.id,
            note=note,
            created_at=now,
        )
    )
    add_audit(
        db,
        actor=actor,
        action="order.status_changed",
        entity="order",
        entity_id=order.id,
        detail={"code": order.code, "from": previous.value, "to": target.value},
    )
    db.commit()
    db.expire(order, ["history", "items"])
    return load_order(db, order.id)


def cancel_order_by_customer(db: Session, order_id: int, user: User, reason: str | None) -> Order:
    order = load_order_for_customer(db, order_id, user.id)
    if order.status != OrderStatus.PENDING:
        raise ConflictError("Solo puedes cancelar un pedido mientras esta pendiente")
    now = utcnow()
    _restore_stock_for_order(db, order, user, f"Cancelacion pedido {order.code}")
    order.status = OrderStatus.CANCELLED
    order.cancelled_at = now
    order.cancellation_reason = reason or "Cancelado por el cliente"
    order.updated_at = now
    if order.payment_status == PaymentStatus.PAID:
        order.payment_status = PaymentStatus.REFUNDED
    db.add(
        OrderStatusHistory(
            order_id=order.id,
            from_status=OrderStatus.PENDING,
            to_status=OrderStatus.CANCELLED,
            changed_by=user.id,
            note=order.cancellation_reason,
            created_at=now,
        )
    )
    add_audit(
        db,
        actor=user,
        action="order.cancelled_by_customer",
        entity="order",
        entity_id=order.id,
        detail={"code": order.code},
    )
    db.commit()
    db.expire(order, ["history", "items"])
    return load_order(db, order.id)


def mark_order_paid(db: Session, order_id: int, actor: User, note: str | None = None) -> Order:
    order = load_order(db, order_id)
    if order.payment_status == PaymentStatus.PAID:
        raise ConflictError("El pedido ya esta marcado como pagado")
    if order.status == OrderStatus.CANCELLED or order.payment_status == PaymentStatus.REFUNDED:
        raise ConflictError("No se puede marcar como pagado un pedido cancelado o reembolsado")
    order.payment_status = PaymentStatus.PAID
    order.updated_at = utcnow()
    add_audit(
        db,
        actor=actor,
        action="order.payment_marked_paid",
        entity="order",
        entity_id=order.id,
        detail={"code": order.code, "note": note},
    )
    db.commit()
    return load_order(db, order.id)
