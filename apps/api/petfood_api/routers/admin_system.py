"""Configuracion, tablero, reportes CSV y auditoria (administracion)."""

from __future__ import annotations

import csv
import io
from datetime import UTC, date, datetime, time, timedelta

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..audit import add_audit
from ..deps import get_db, require_admin, require_staff
from ..enums import OrderStatus, PaymentStatus, Role
from ..errors import BadRequestError, NotFoundError
from ..models import AuditLog, Order, OrderItem, Product, StoreConfig, User, utcnow
from ..schemas import (
    AuditLogOut,
    DashboardOut,
    RecentOrder,
    SalesDay,
    StatusCount,
    StoreConfigOut,
    StoreConfigUpdate,
    TopProduct,
)
from ..services.orders import OPEN_STATUSES

router = APIRouter(prefix="/admin", tags=["Administracion - Sistema"])


# ---------------------------------------------------------------------------
# Configuracion de la tienda
# ---------------------------------------------------------------------------


def _get_config(db: Session) -> StoreConfig:
    config = db.get(StoreConfig, 1)
    if config is None:
        raise NotFoundError("Configuracion de tienda no inicializada")
    return config


@router.get(
    "/settings", response_model=StoreConfigOut, summary="Obtener configuracion de la tienda"
)
def admin_get_settings(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> StoreConfigOut:
    return StoreConfigOut.model_validate(_get_config(db))


@router.put(
    "/settings", response_model=StoreConfigOut, summary="Actualizar configuracion de la tienda"
)
def admin_update_settings(
    payload: StoreConfigUpdate,
    actor: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> StoreConfigOut:
    config = _get_config(db)
    for field, value in payload.model_dump().items():
        setattr(config, field, value)
    config.updated_at = utcnow()
    add_audit(
        db,
        actor=actor,
        action="settings.updated",
        entity="store_config",
        entity_id=1,
        detail={"fields": sorted(payload.model_dump().keys())},
    )
    db.commit()
    db.refresh(config)
    return StoreConfigOut.model_validate(config)


# ---------------------------------------------------------------------------
# Tablero
# ---------------------------------------------------------------------------


@router.get("/dashboard", response_model=DashboardOut, summary="Indicadores del tablero")
def admin_dashboard(
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> DashboardOut:
    now = datetime.now(UTC)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start_30 = now - timedelta(days=30)
    start_7 = today_start - timedelta(days=6)

    paid = Order.payment_status == PaymentStatus.PAID
    revenue_today = db.scalar(
        select(func.coalesce(func.sum(Order.total_cents), 0)).where(
            paid, Order.created_at >= today_start
        )
    )
    revenue_30d = db.scalar(
        select(func.coalesce(func.sum(Order.total_cents), 0)).where(
            paid, Order.created_at >= start_30
        )
    )

    orders_today = db.scalar(
        select(func.count()).select_from(Order).where(Order.created_at >= today_start)
    )
    orders_total = db.scalar(select(func.count()).select_from(Order))
    orders_open = db.scalar(
        select(func.count()).select_from(Order).where(Order.status.in_(OPEN_STATUSES))
    )
    customers_count = db.scalar(
        select(func.count()).select_from(User).where(User.role == Role.CUSTOMER)
    )
    active_products = db.scalar(
        select(func.count()).select_from(Product).where(Product.is_active.is_(True))
    )
    low_stock_count = db.scalar(
        select(func.count())
        .select_from(Product)
        .where(Product.is_active.is_(True), Product.stock <= Product.low_stock_threshold)
    )

    status_counts = dict(
        db.execute(select(Order.status, func.count(Order.id)).group_by(Order.status)).all()
    )
    orders_by_status = [
        StatusCount(status=status, count=int(status_counts.get(status, 0)))
        for status in OrderStatus
    ]

    top_rows = db.execute(
        select(
            OrderItem.product_id,
            func.max(OrderItem.product_name),
            func.coalesce(func.sum(OrderItem.quantity), 0),
            func.coalesce(func.sum(OrderItem.line_total_cents), 0),
        )
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.status != OrderStatus.CANCELLED)
        .group_by(OrderItem.product_id)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(5)
    ).all()
    top_products = [
        TopProduct(
            product_id=int(pid), name=str(name), units_sold=int(units), revenue_cents=int(revenue)
        )
        for pid, name, units, revenue in top_rows
    ]

    recent_rows = db.execute(
        select(Order, User.name)
        .join(User, User.id == Order.customer_id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .limit(5)
    ).all()
    recent_orders = [
        RecentOrder(
            id=order.id,
            code=order.code,
            customer_name=customer_name,
            total_cents=order.total_cents,
            status=order.status,
            payment_status=order.payment_status,
            created_at=order.created_at,
        )
        for order, customer_name in recent_rows
    ]

    sales_rows = db.execute(
        select(Order.created_at, Order.total_cents).where(paid, Order.created_at >= start_7)
    ).all()
    daily: dict[str, list[int]] = {}
    for created_at, total_cents in sales_rows:
        key = created_at.astimezone(UTC).date().isoformat()
        bucket = daily.setdefault(key, [0, 0])
        bucket[0] += int(total_cents)
        bucket[1] += 1
    sales_last_7_days = [
        SalesDay(
            date=(start_7 + timedelta(days=offset)).date().isoformat(),
            revenue_cents=daily.get((start_7 + timedelta(days=offset)).date().isoformat(), [0, 0])[
                0
            ],
            orders=daily.get((start_7 + timedelta(days=offset)).date().isoformat(), [0, 0])[1],
        )
        for offset in range(7)
    ]

    return DashboardOut(
        revenue_today_cents=int(revenue_today or 0),
        revenue_30d_cents=int(revenue_30d or 0),
        orders_today=int(orders_today or 0),
        orders_total=int(orders_total or 0),
        orders_open=int(orders_open or 0),
        customers_count=int(customers_count or 0),
        active_products=int(active_products or 0),
        low_stock_count=int(low_stock_count or 0),
        orders_by_status=orders_by_status,
        top_products=top_products,
        recent_orders=recent_orders,
        sales_last_7_days=sales_last_7_days,
    )


# ---------------------------------------------------------------------------
# Reporte CSV de ventas
# ---------------------------------------------------------------------------


def _format_money(cents: int, decimals: int) -> str:
    return f"{cents / (10**decimals):.{decimals}f}"


@router.get("/reports/sales.csv", summary="Exportar pedidos a CSV")
def sales_report_csv(
    date_from: date | None = Query(default=None, description="Fecha inicial UTC (YYYY-MM-DD)"),
    date_to: date | None = Query(
        default=None, description="Fecha final UTC inclusive (YYYY-MM-DD)"
    ),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> Response:
    if date_from and date_to and date_from > date_to:
        raise BadRequestError("La fecha inicial no puede ser posterior a la fecha final")
    config = db.get(StoreConfig, 1)
    decimals = config.currency_decimals if config else 0
    currency = config.currency if config else "COP"

    stmt = (
        select(Order)
        .options(selectinload(Order.customer), selectinload(Order.items))
        .order_by(Order.created_at.asc(), Order.id.asc())
    )
    if date_from:
        stmt = stmt.where(Order.created_at >= datetime.combine(date_from, time.min, tzinfo=UTC))
    if date_to:
        exclusive = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=UTC)
        stmt = stmt.where(Order.created_at < exclusive)
    orders = list(db.scalars(stmt).all())

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "codigo",
            "fecha_utc",
            "cliente",
            "correo",
            "estado",
            "entrega",
            "metodo_pago",
            "estado_pago",
            "subtotal",
            "envio",
            "total",
            "moneda",
            "unidades",
        ]
    )
    for order in orders:
        writer.writerow(
            [
                order.code,
                order.created_at.astimezone(UTC).isoformat(timespec="seconds"),
                order.customer.name,
                order.customer.email,
                order.status.value,
                order.fulfillment_type.value,
                order.payment_method.value,
                order.payment_status.value,
                _format_money(order.subtotal_cents, decimals),
                _format_money(order.delivery_fee_cents, decimals),
                _format_money(order.total_cents, decimals),
                currency,
                sum(item.quantity for item in order.items),
            ]
        )
    content = ("\ufeff" + buffer.getvalue()).encode("utf-8")
    filename = f"petfood-ventas-{datetime.now(UTC):%Y%m%d-%H%M%S}.csv"
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------------------------------------------------------------------------
# Auditoria
# ---------------------------------------------------------------------------


@router.get(
    "/audit-logs", response_model=list[AuditLogOut], summary="Consultar bitacora de auditoria"
)
def audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    entity: str | None = Query(default=None, max_length=60),
    action: str | None = Query(default=None, max_length=80),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AuditLog]:
    stmt = select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)
    if entity:
        stmt = stmt.where(AuditLog.entity == entity)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    return list(db.scalars(stmt).all())
