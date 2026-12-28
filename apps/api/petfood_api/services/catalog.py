"""Consultas y serializacion del catalogo (categorias, productos y favoritos)."""

from __future__ import annotations

from math import ceil

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, joinedload

from ..database import fold_text
from ..enums import OrderStatus
from ..errors import NotFoundError
from ..models import Category, Favorite, Order, OrderItem, Product
from ..schemas import CategoryOut, ProductOut, ProductPage


def _units_sold_map(db: Session, product_ids: list[int]) -> dict[int, int]:
    if not product_ids:
        return {}
    rows = db.execute(
        select(OrderItem.product_id, func.coalesce(func.sum(OrderItem.quantity), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(OrderItem.product_id.in_(product_ids), Order.status != OrderStatus.CANCELLED)
        .group_by(OrderItem.product_id)
    ).all()
    return {int(product_id): int(units) for product_id, units in rows}


def units_sold_for(db: Session, product_id: int) -> int:
    return _units_sold_map(db, [product_id]).get(product_id, 0)


def serialize_product(product: Product, units_sold: int = 0) -> ProductOut:
    product.units_sold = units_sold  # atributo no mapeado leido por ProductOut
    return ProductOut.model_validate(product)


def serialize_products(db: Session, products: list[Product]) -> list[ProductOut]:
    sold = _units_sold_map(db, [product.id for product in products])
    return [serialize_product(product, sold.get(product.id, 0)) for product in products]


def list_categories(db: Session, *, active_only: bool = True) -> list[CategoryOut]:
    stmt = (
        select(Category, func.count(Product.id))
        .outerjoin(Product, Product.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.sort_order.asc(), Category.name.asc())
    )
    if active_only:
        stmt = stmt.where(Category.is_active.is_(True))
    rows = db.execute(stmt).all()
    result: list[CategoryOut] = []
    for category, product_count in rows:
        category.product_count = int(product_count)
        result.append(CategoryOut.model_validate(category))
    return result


def get_category(db: Session, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise NotFoundError("Categoria no encontrada")
    return category


def _apply_product_filters(
    stmt: Select,
    *,
    q: str | None,
    category_slug: str | None,
    category_id: int | None,
    on_sale: bool | None,
    featured: bool | None,
    include_inactive: bool,
    low_stock: bool | None,
) -> Select:
    stmt = stmt.join(Product.category)
    if not include_inactive:
        stmt = stmt.where(Product.is_active.is_(True), Category.is_active.is_(True))
    if category_slug:
        stmt = stmt.where(Category.slug == category_slug)
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if q and q.strip():
        term = f"%{fold_text(q.strip())}%"
        stmt = stmt.where(
            or_(
                func.petfood_fold(Product.name).like(term),
                func.petfood_fold(Product.description).like(term),
            )
        )
    if on_sale is not None:
        on_sale_condition = Product.compare_at_price_cents.is_not(None) & (
            Product.compare_at_price_cents > Product.price_cents
        )
        stmt = stmt.where(on_sale_condition if on_sale else ~on_sale_condition)
    if featured is not None:
        stmt = stmt.where(Product.is_featured.is_(featured))
    if low_stock is not None:
        low_stock_condition = Product.stock <= Product.low_stock_threshold
        stmt = stmt.where(low_stock_condition if low_stock else ~low_stock_condition)
    return stmt


def _apply_product_sort(stmt: Select, sort: str) -> Select:
    if sort == "price_asc":
        return stmt.order_by(Product.price_cents.asc(), Product.name.asc())
    if sort == "price_desc":
        return stmt.order_by(Product.price_cents.desc(), Product.name.asc())
    if sort == "name":
        return stmt.order_by(Product.name.asc())
    return stmt.order_by(Product.created_at.desc(), Product.id.desc())


def list_products(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 12,
    q: str | None = None,
    category_slug: str | None = None,
    category_id: int | None = None,
    on_sale: bool | None = None,
    featured: bool | None = None,
    include_inactive: bool = False,
    low_stock: bool | None = None,
    sort: str = "newest",
) -> ProductPage:
    base = select(Product).options(joinedload(Product.category))
    base = _apply_product_filters(
        base,
        q=q,
        category_slug=category_slug,
        category_id=category_id,
        on_sale=on_sale,
        featured=featured,
        include_inactive=include_inactive,
        low_stock=low_stock,
    )
    count_stmt = select(func.count()).select_from(base.order_by(None).subquery())
    total = int(db.scalar(count_stmt) or 0)
    stmt = _apply_product_sort(base, sort).offset((page - 1) * page_size).limit(page_size)
    products = list(db.scalars(stmt).unique().all())
    return ProductPage(
        items=serialize_products(db, products),
        total=total,
        page=page,
        page_size=page_size,
        pages=ceil(total / page_size) if total else 0,
    )


def get_public_product(db: Session, identifier: str) -> Product:
    stmt = (
        select(Product)
        .options(joinedload(Product.category))
        .where(Product.is_active.is_(True), Product.category.has(Category.is_active.is_(True)))
    )
    if identifier.isdigit():
        stmt = stmt.where(Product.id == int(identifier))
    else:
        stmt = stmt.where(Product.slug == identifier)
    product = db.scalar(stmt)
    if product is None:
        raise NotFoundError("Producto no encontrado")
    return product


def get_admin_product(db: Session, product_id: int) -> Product:
    product = db.scalar(
        select(Product).options(joinedload(Product.category)).where(Product.id == product_id)
    )
    if product is None:
        raise NotFoundError("Producto no encontrado")
    return product


def list_favorites(db: Session, user_id: int) -> list[ProductOut]:
    products = list(
        db.scalars(
            select(Product)
            .join(Favorite, Favorite.product_id == Product.id)
            .options(joinedload(Product.category))
            .where(
                Favorite.user_id == user_id,
                Product.is_active.is_(True),
                Product.category.has(Category.is_active.is_(True)),
            )
            .order_by(Favorite.created_at.desc())
        )
        .unique()
        .all()
    )
    return serialize_products(db, products)
