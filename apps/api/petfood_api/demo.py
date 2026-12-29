"""Datos de demostracion para mostrar el sistema en funcionamiento desde el primer inicio.

El sembrado solo se ejecuta sobre una base recien creada (sin pedidos ni clientes) y es
idempotente: si ya existen clientes u pedidos no vuelve a insertar nada. Se puede desactivar con
``PETFOOD_SEED_DEMO_DATA=false`` (API) o desmarcando la casilla del asistente / editando
``seed_demo_data`` en ``desktop.json`` (escritorio).
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from .audit import add_audit
from .config import Settings
from .enums import (
    FulfillmentType,
    InventoryReason,
    OrderStatus,
    PaymentMethod,
    Role,
)
from .models import (
    Address,
    AuditLog,
    Favorite,
    InventoryMovement,
    Order,
    OrderStatusHistory,
    Product,
    StoreConfig,
    User,
    utcnow,
)
from .schemas import OrderCreate, OrderItemCreate
from .security import hash_password
from .services.orders import (
    cancel_order_by_customer,
    create_order,
    mark_order_paid,
    transition_order,
)

DEMO_MARKER_EMAIL = "laura.gomez@petfood.com"
DEMO_CUSTOMER_PASSWORD = "Cliente1234!"
DEMO_STAFF_PASSWORD = "Empleado1234!"

DEMO_CUSTOMERS: tuple[dict[str, Any], ...] = (
    {
        "name": "Laura Gómez",
        "email": "laura.gomez@petfood.com",
        "phone": "300 555 1122",
        "label": "Casa",
        "line1": "Carrera 45 # 12-34, apto 302",
        "city": "Bogotá",
        "notes": "Portón azul, llamar al llegar",
    },
    {
        "name": "Carlos Ramírez",
        "email": "carlos.ramirez@petfood.com",
        "phone": "311 555 3344",
        "label": "Casa",
        "line1": "Calle 80 # 20-15",
        "city": "Bogotá",
        "notes": "Conjunto residencial, torre 2",
    },
    {
        "name": "María Fernanda López",
        "email": "maria.lopez@petfood.com",
        "phone": "320 555 5566",
        "label": "Apartamento",
        "line1": "Avenida Suba # 110-22, apto 501",
        "city": "Bogotá",
        "notes": None,
    },
)

DEMO_STAFF: dict[str, str] = {
    "name": "Andrés Martínez",
    "email": "empleado@petfood.com",
    "phone": "310 555 7788",
}

DEMO_FAVORITES: dict[int, tuple[str, ...]] = {
    0: ("adulto-premium-res-4kg", "atun-liofilizado-gatos-50g"),
    1: ("gato-adulto-salmon-3kg", "snacks-dentales-perro-180g"),
    2: ("pate-pavo-gato-85g",),
}

# Cada pedido de demostracion usa slug de producto y cantidad; los estados finales se construyen
# con los servicios reales de pedidos para mantener stock, historial, pagos y auditoria coherentes.
DEMO_ORDERS: tuple[dict[str, Any], ...] = (
    {
        "customer": 0,
        "items": (("adulto-premium-res-4kg", 1), ("snacks-dentales-perro-180g", 2)),
        "fulfillment": FulfillmentType.DELIVERY,
        "payment": PaymentMethod.CASH,
        "days_ago": 0,
        "stage": "PENDING",
        "notes": "Llamar al llegar, el timbre no suena.",
    },
    {
        "customer": 2,
        "items": (("gato-adulto-salmon-3kg", 1), ("atun-liofilizado-gatos-50g", 2)),
        "fulfillment": FulfillmentType.PICKUP,
        "payment": PaymentMethod.TRANSFER,
        "days_ago": 0,
        "stage": "CONFIRMED_PAID",
        "notes": "Pasaré por la tarde.",
    },
    {
        "customer": 1,
        "items": (("cachorro-pollo-arroz-2kg", 1), ("pate-pavo-gato-85g", 3)),
        "fulfillment": FulfillmentType.DELIVERY,
        "payment": PaymentMethod.CASH,
        "days_ago": 0,
        "stage": "PREPARING",
        "notes": None,
    },
    {
        "customer": 0,
        "items": (("mezcla-aves-cantoras-500g", 1), ("bloques-roedores-400g", 1)),
        "fulfillment": FulfillmentType.PICKUP,
        "payment": PaymentMethod.CASH,
        "days_ago": 1,
        "stage": "READY",
        "notes": "Recoge mi esposo a las 5 p. m.",
    },
    {
        "customer": 2,
        "items": (("gato-esterilizado-pollo-1-5kg", 1), ("alimento-peces-tropicales-100g", 1)),
        "fulfillment": FulfillmentType.DELIVERY,
        "payment": PaymentMethod.CASH,
        "days_ago": 1,
        "stage": "OUT_FOR_DELIVERY",
        "notes": None,
    },
    {
        "customer": 0,
        "items": (("adulto-premium-res-4kg", 1), ("snacks-dentales-perro-180g", 1)),
        "fulfillment": FulfillmentType.DELIVERY,
        "payment": PaymentMethod.CASH,
        "days_ago": 2,
        "stage": "DELIVERED",
        "notes": None,
    },
    {
        "customer": 1,
        "items": (("gato-adulto-salmon-3kg", 1), ("atun-liofilizado-gatos-50g", 2)),
        "fulfillment": FulfillmentType.PICKUP,
        "payment": PaymentMethod.TRANSFER,
        "days_ago": 3,
        "stage": "DELIVERED",
        "notes": None,
    },
    {
        "customer": 2,
        "items": (("cachorro-pollo-arroz-2kg", 2), ("pate-pavo-gato-85g", 1)),
        "fulfillment": FulfillmentType.DELIVERY,
        "payment": PaymentMethod.TRANSFER,
        "days_ago": 4,
        "stage": "DELIVERED",
        "notes": "Entregar en portería si no respondo.",
    },
    {
        "customer": 0,
        "items": (("bloques-roedores-400g", 2),),
        "fulfillment": FulfillmentType.PICKUP,
        "payment": PaymentMethod.CASH,
        "days_ago": 5,
        "stage": "DELIVERED",
        "notes": None,
    },
    {
        "customer": 1,
        "items": (("gato-esterilizado-pollo-1-5kg", 1),),
        "fulfillment": FulfillmentType.DELIVERY,
        "payment": PaymentMethod.TRANSFER,
        "days_ago": 2,
        "stage": "CANCELLED_REFUNDED",
        "notes": "Pago por transferencia antes de cancelar.",
    },
    {
        "customer": 2,
        "items": (("mezcla-aves-cantoras-500g", 1),),
        "fulfillment": FulfillmentType.PICKUP,
        "payment": PaymentMethod.CASH,
        "days_ago": 1,
        "stage": "CANCELLED_PENDING",
        "notes": None,
    },
)

_ORDER_EVENT_OFFSETS: dict[OrderStatus, int] = {
    OrderStatus.PENDING: 0,
    OrderStatus.CONFIRMED: 5,
    OrderStatus.PREPARING: 15,
    OrderStatus.READY: 40,
    OrderStatus.OUT_FOR_DELIVERY: 50,
    OrderStatus.DELIVERED: 90,
}


def _demo_created_at(now: datetime, days_ago: int, slot: int) -> datetime:
    """Reparte los pedidos en la ultima semana sin generar fechas futuras."""
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if days_ago <= 0:
        elapsed = max(1.0, (now - today_start).total_seconds())
        fractions = (0.2, 0.5, 0.75)
        return today_start + timedelta(seconds=elapsed * fractions[min(slot, len(fractions) - 1)])
    day = today_start - timedelta(days=days_ago)
    return day + timedelta(hours=14, minutes=5 + (slot * 13) % 45)


def _backdate_order(db: Session, order: Order, created_at: datetime, now: datetime) -> None:
    """Ajusta las fechas del pedido, su historial y sus movimientos para el grafico semanal."""
    history = list(
        db.scalars(
            select(OrderStatusHistory)
            .where(OrderStatusHistory.order_id == order.id)
            .order_by(OrderStatusHistory.id)
        ).all()
    )
    offsets: list[int] = []
    for event in history:
        if event.to_status == OrderStatus.CANCELLED:
            offsets.append(2 if len(history) == 2 else 25)
        else:
            offsets.append(_ORDER_EVENT_OFFSETS.get(event.to_status, 0))

    max_offset_seconds = max(offsets, default=0) * 60.0
    span = max(0.0, (now - created_at).total_seconds()) * 0.9
    factor = min(1.0, span / max_offset_seconds) if max_offset_seconds > 0 and span else 1.0
    times = [created_at + timedelta(seconds=offset * 60 * factor) for offset in offsets]

    status_times: dict[OrderStatus, datetime] = {}
    for event, moment in zip(history, times, strict=True):
        event.created_at = moment
        status_times[event.to_status] = moment

    order.created_at = created_at
    order.updated_at = times[-1] if times else created_at
    order.confirmed_at = status_times.get(OrderStatus.CONFIRMED)
    order.ready_at = status_times.get(OrderStatus.READY)
    order.delivered_at = status_times.get(OrderStatus.DELIVERED)
    order.cancelled_at = status_times.get(OrderStatus.CANCELLED)
    code_parts = order.code.split("-")
    if len(code_parts) >= 2 and code_parts[1] != str(created_at.year):
        order.code = f"PF-{created_at.year}-{order.id:06d}"
    db.execute(
        update(InventoryMovement)
        .where(InventoryMovement.order_id == order.id)
        .values(created_at=created_at)
    )
    db.execute(
        update(AuditLog)
        .where(AuditLog.entity == "order", AuditLog.entity_id == str(order.id))
        .values(created_at=created_at)
    )
    db.commit()


def seed_demo_data(db: Session, settings: Settings) -> bool:
    """Crea clientes, empleado, direcciones, favoritos y pedidos de ejemplo si la base esta limpia.

    Devuelve ``True`` cuando inserta los datos; ``False`` si ya hay actividad real o demo.
    """
    # La configuracion de tienda se lee de la base para respetar cambios hechos por el admin.
    existing_orders = db.scalar(select(func.count()).select_from(Order)) or 0
    existing_customers = (
        db.scalar(select(func.count()).select_from(User).where(User.role == Role.CUSTOMER)) or 0
    )
    if existing_orders or existing_customers:
        return False

    products = list(db.scalars(select(Product).order_by(Product.id)).all())
    products_by_slug = {product.slug: product for product in products}
    if not products_by_slug:
        return False

    config = db.get(StoreConfig, 1)
    delivery_enabled = True if config is None else config.delivery_enabled
    pickup_enabled = True if config is None else config.pickup_enabled
    if not delivery_enabled and not pickup_enabled:
        return False

    admin = db.scalar(select(User).where(User.role == Role.ADMIN).order_by(User.id))
    now = utcnow()
    customer_hash = hash_password(DEMO_CUSTOMER_PASSWORD)
    staff_hash = hash_password(DEMO_STAFF_PASSWORD)

    customers: list[User] = []
    for index, spec in enumerate(DEMO_CUSTOMERS):
        created = now - timedelta(days=26 - index * 4)
        customer = User(
            name=spec["name"],
            email=spec["email"],
            phone=spec["phone"],
            password_hash=customer_hash,
            role=Role.CUSTOMER,
            is_active=True,
            created_at=created,
            updated_at=created,
            last_login_at=now - timedelta(days=1),
        )
        db.add(customer)
        db.flush()
        db.add(
            Address(
                user_id=customer.id,
                label=spec["label"],
                recipient_name=spec["name"],
                phone=spec["phone"],
                line1=spec["line1"],
                city=spec["city"],
                notes=spec["notes"],
                is_default=True,
                created_at=created,
                updated_at=created,
            )
        )
        customers.append(customer)
    db.flush()

    staff_created = now - timedelta(days=30)
    staff = User(
        name=DEMO_STAFF["name"],
        email=DEMO_STAFF["email"],
        phone=DEMO_STAFF["phone"],
        password_hash=staff_hash,
        role=Role.STAFF,
        is_active=True,
        created_at=staff_created,
        updated_at=staff_created,
        last_login_at=now - timedelta(hours=3),
    )
    db.add(staff)
    db.flush()
    actor = admin or staff

    for customer_index, slugs in DEMO_FAVORITES.items():
        for slug in slugs:
            product = products_by_slug.get(slug)
            if product is not None:
                db.add(
                    Favorite(
                        user_id=customers[customer_index].id,
                        product_id=product.id,
                        created_at=now - timedelta(days=4),
                    )
                )

    # Movimiento manual de inventario para mostrar entradas y trazabilidad
    restock_product = products_by_slug.get("adulto-premium-res-4kg")
    if restock_product is not None:
        restock_product.stock += 10
        restock_product.updated_at = now - timedelta(days=6)
        db.add(
            InventoryMovement(
                product_id=restock_product.id,
                delta=10,
                reason=InventoryReason.ADJUSTMENT,
                created_by=actor.id,
                note="Compra a proveedor - factura 1042",
                stock_after=restock_product.stock,
                created_at=now - timedelta(days=6),
            )
        )
        add_audit(
            db,
            actor=actor,
            action="inventory.adjusted",
            entity="product",
            entity_id=restock_product.id,
            detail={
                "delta": 10,
                "stock_after": restock_product.stock,
                "note": "Compra a proveedor - factura 1042",
            },
        )
    for customer in customers:
        add_audit(
            db,
            actor=customer,
            action="auth.registered",
            entity="user",
            entity_id=customer.id,
            detail={"email": customer.email, "demo": True},
        )
    add_audit(
        db,
        actor=actor,
        action="user.created",
        entity="user",
        entity_id=staff.id,
        detail={"email": staff.email, "role": staff.role.value},
    )
    db.commit()
    db.expire_all()

    today_slot = 0
    created_orders = 0
    for index, spec in enumerate(DEMO_ORDERS):
        fulfillment: FulfillmentType = spec["fulfillment"]
        if fulfillment == FulfillmentType.DELIVERY and not delivery_enabled:
            continue
        if fulfillment == FulfillmentType.PICKUP and not pickup_enabled:
            continue
        customer = customers[spec["customer"]]
        address = db.scalar(
            select(Address).where(Address.user_id == customer.id, Address.is_default.is_(True))
        )
        items: list[OrderItemCreate] = []
        for slug, quantity in spec["items"]:
            product = products_by_slug.get(slug)
            if product is not None:
                items.append(OrderItemCreate(product_id=product.id, quantity=quantity))
        if not items:
            continue
        if fulfillment == FulfillmentType.DELIVERY and address is None:
            continue
        payload = OrderCreate(
            items=items,
            fulfillment_type=fulfillment,
            payment_method=spec["payment"],
            address_id=address.id if fulfillment == FulfillmentType.DELIVERY and address else None,
            notes=spec["notes"],
            client_order_id=f"demo-pedido-{index + 1:02d}",
        )
        order = create_order(db, customer, payload, settings)
        stage: str = spec["stage"]

        if stage != "PENDING" and stage != "CANCELLED_PENDING":
            order = transition_order(db, order, OrderStatus.CONFIRMED, actor, "Pedido confirmado")
        if stage == "CANCELLED_PENDING":
            order = cancel_order_by_customer(
                db, order.id, customer, "Cambié de opinión antes de la confirmación"
            )
        elif stage == "CANCELLED_REFUNDED":
            mark_order_paid(db, order.id, actor, "Transferencia verificada")
            order = transition_order(
                db, order, OrderStatus.CANCELLED, actor, "Cliente desistió antes del despacho"
            )
        else:
            if stage == "CONFIRMED_PAID":
                mark_order_paid(db, order.id, actor, "Transferencia verificada")
            if stage in {"PREPARING", "READY", "OUT_FOR_DELIVERY", "DELIVERED"}:
                order = transition_order(
                    db, order, OrderStatus.PREPARING, actor, "Empacando el pedido"
                )
            if stage in {"READY", "OUT_FOR_DELIVERY", "DELIVERED"}:
                order = transition_order(db, order, OrderStatus.READY, actor, "Pedido listo")
            if stage == "OUT_FOR_DELIVERY" or (
                stage == "DELIVERED" and fulfillment == FulfillmentType.DELIVERY
            ):
                order = transition_order(
                    db, order, OrderStatus.OUT_FOR_DELIVERY, actor, "Asignado al domiciliario"
                )
            if stage == "DELIVERED":
                order = transition_order(
                    db, order, OrderStatus.DELIVERED, actor, "Entregado al cliente"
                )

        days_ago = int(spec["days_ago"])
        slot = today_slot if days_ago <= 0 else index
        created_at = _demo_created_at(now, days_ago, slot)
        _backdate_order(db, order, created_at, now)
        if days_ago <= 0:
            today_slot += 1
        created_orders += 1

    add_audit(
        db,
        actor=actor,
        action="demo.seeded",
        entity="system",
        entity_id=None,
        detail={
            "customers": len(customers),
            "staff": 1,
            "orders": created_orders,
            "note": "Datos de demostracion de PetFood",
        },
    )
    db.commit()
    db.expire_all()
    return True


def count_demo_orders() -> int:
    """Numero de pedidos de ejemplo definidos (util para documentacion y pruebas)."""
    return len(DEMO_ORDERS)
