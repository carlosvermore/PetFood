"""Administracion de categorias, productos, imagenes e inventario."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from ..audit import add_audit
from ..config import Settings
from ..deps import get_db, get_settings, require_staff
from ..enums import InventoryReason
from ..errors import BadRequestError, ConflictError, NotFoundError
from ..models import Category, InventoryMovement, OrderItem, Product, User, utcnow
from ..schemas import (
    CategoryCreate,
    CategoryOut,
    CategoryUpdate,
    InventoryAdjustIn,
    InventoryMovementOut,
    ProductCreate,
    ProductOut,
    ProductPage,
    ProductUpdate,
)
from ..services.catalog import (
    get_admin_product,
    get_category,
    list_categories,
    list_products,
    serialize_product,
    units_sold_for,
)
from ..services.media import delete_uploaded_image, save_product_image
from ..services.slugs import slugify, unique_category_slug, unique_product_slug

router = APIRouter(prefix="/admin", tags=["Administracion - Catalogo"])


# ---------------------------------------------------------------------------
# Categorias
# ---------------------------------------------------------------------------


@router.get("/categories", response_model=list[CategoryOut], summary="Listar todas las categorias")
def admin_categories(
    _: User = Depends(require_staff), db: Session = Depends(get_db)
) -> list[CategoryOut]:
    return list_categories(db, active_only=False)


@router.post(
    "/categories",
    response_model=CategoryOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear categoria",
)
def create_category(
    payload: CategoryCreate,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> CategoryOut:
    base_slug = payload.slug or slugify(payload.name, fallback="categoria")
    category = Category(
        name=payload.name,
        slug=unique_category_slug(db, base_slug),
        description=payload.description,
        icon=payload.icon,
        sort_order=payload.sort_order,
        is_active=payload.is_active,
    )
    db.add(category)
    db.flush()
    add_audit(
        db,
        actor=actor,
        action="category.created",
        entity="category",
        entity_id=category.id,
        detail={"name": category.name, "slug": category.slug},
    )
    db.commit()
    db.refresh(category)
    return CategoryOut.model_validate(category)


@router.patch(
    "/categories/{category_id}", response_model=CategoryOut, summary="Actualizar categoria"
)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> CategoryOut:
    category = get_category(db, category_id)
    fields = payload.model_dump(exclude_unset=True)
    for field in ("name", "slug", "sort_order", "is_active"):
        if field in fields and fields[field] is None:
            raise BadRequestError(f"El campo {field} no puede ser nulo")
    if "slug" in fields and fields["slug"] != category.slug:
        fields["slug"] = unique_category_slug(db, fields["slug"], exclude_id=category.id)
    for field, value in fields.items():
        setattr(category, field, value)
    category.updated_at = utcnow()
    add_audit(
        db,
        actor=actor,
        action="category.updated",
        entity="category",
        entity_id=category.id,
        detail={"fields": sorted(fields)},
    )
    db.commit()
    db.refresh(category)
    count = db.scalar(
        select(func.count()).select_from(Product).where(Product.category_id == category.id)
    )
    category.product_count = int(count or 0)
    return CategoryOut.model_validate(category)


@router.delete(
    "/categories/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar categoria",
)
def delete_category(
    category_id: int,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> Response:
    category = get_category(db, category_id)
    count = db.scalar(
        select(func.count()).select_from(Product).where(Product.category_id == category.id)
    )
    if count:
        raise ConflictError("No se puede eliminar la categoria porque tiene productos asociados")
    add_audit(
        db,
        actor=actor,
        action="category.deleted",
        entity="category",
        entity_id=category.id,
        detail={"name": category.name},
    )
    db.delete(category)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Productos
# ---------------------------------------------------------------------------


@router.get("/products", response_model=ProductPage, summary="Listar productos (incluye inactivos)")
def admin_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    q: str | None = Query(default=None, max_length=120),
    category_id: int | None = Query(default=None, gt=0),
    low_stock: bool | None = Query(default=None),
    on_sale: bool | None = Query(default=None),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ProductPage:
    return list_products(
        db,
        page=page,
        page_size=page_size,
        q=q,
        category_id=category_id,
        low_stock=low_stock,
        on_sale=on_sale,
        include_inactive=True,
    )


@router.get("/products/{product_id}", response_model=ProductOut, summary="Detalle de producto")
def admin_product(
    product_id: int,
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ProductOut:
    product = get_admin_product(db, product_id)
    return serialize_product(product, units_sold_for(db, product.id))


@router.post(
    "/products",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear producto",
)
def create_product(
    payload: ProductCreate,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ProductOut:
    get_category(db, payload.category_id)
    base_slug = payload.slug or slugify(payload.name, fallback="producto")
    product = Product(
        category_id=payload.category_id,
        name=payload.name,
        slug=unique_product_slug(db, base_slug),
        description=payload.description.strip(),
        price_cents=payload.price_cents,
        compare_at_price_cents=payload.compare_at_price_cents,
        stock=payload.stock,
        low_stock_threshold=payload.low_stock_threshold,
        image_url=payload.image_url,
        is_active=payload.is_active,
        is_featured=payload.is_featured,
    )
    db.add(product)
    db.flush()
    if product.stock > 0:
        db.add(
            InventoryMovement(
                product_id=product.id,
                delta=product.stock,
                reason=InventoryReason.ADJUSTMENT,
                created_by=actor.id,
                note="Stock inicial",
                stock_after=product.stock,
            )
        )
    add_audit(
        db,
        actor=actor,
        action="product.created",
        entity="product",
        entity_id=product.id,
        detail={"name": product.name, "price_cents": product.price_cents, "stock": product.stock},
    )
    db.commit()
    product = get_admin_product(db, product.id)
    return serialize_product(product, 0)


@router.patch("/products/{product_id}", response_model=ProductOut, summary="Actualizar producto")
def update_product(
    product_id: int,
    payload: ProductUpdate,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ProductOut:
    product = get_admin_product(db, product_id)
    fields = payload.model_dump(exclude_unset=True)
    non_nullable = {
        "name",
        "category_id",
        "description",
        "price_cents",
        "low_stock_threshold",
        "is_active",
        "is_featured",
    }
    for field in non_nullable:
        if field in fields and fields[field] is None:
            raise BadRequestError(f"El campo {field} no puede ser nulo")
    if "category_id" in fields:
        get_category(db, fields["category_id"])

    effective_price = fields.get("price_cents", product.price_cents)
    effective_compare = fields.get("compare_at_price_cents", product.compare_at_price_cents)
    if effective_price <= 0:
        raise BadRequestError("El precio debe ser mayor que cero")
    if effective_compare is not None and effective_compare <= effective_price:
        raise BadRequestError("El precio anterior debe ser mayor que el precio actual")

    old_image = product.image_url
    for field, value in fields.items():
        setattr(product, field, value)
    product.updated_at = utcnow()
    if "image_url" in fields and fields["image_url"] != old_image:
        delete_uploaded_image(old_image, settings)
    add_audit(
        db,
        actor=actor,
        action="product.updated",
        entity="product",
        entity_id=product.id,
        detail={"fields": sorted(fields)},
    )
    db.commit()
    product = get_admin_product(db, product.id)
    return serialize_product(product, units_sold_for(db, product.id))


@router.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar o desactivar producto",
)
def delete_product(
    product_id: int,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    product = get_admin_product(db, product_id)
    referenced = db.scalar(
        select(func.count()).select_from(OrderItem).where(OrderItem.product_id == product.id)
    )
    if referenced:
        product.is_active = False
        product.updated_at = utcnow()
        add_audit(
            db,
            actor=actor,
            action="product.deactivated",
            entity="product",
            entity_id=product.id,
            detail={"reason": "referenced_by_orders"},
        )
    else:
        delete_uploaded_image(product.image_url, settings)
        db.delete(product)
        add_audit(db, actor=actor, action="product.deleted", entity="product", entity_id=product_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/products/{product_id}/image",
    response_model=ProductOut,
    summary="Subir imagen de producto",
)
async def upload_product_image(
    product_id: int,
    file: UploadFile = File(...),
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ProductOut:
    product = get_admin_product(db, product_id)
    content = await file.read(settings.max_upload_bytes + 1)
    image_url = save_product_image(content, file.content_type, settings)
    old_image = product.image_url
    product.image_url = image_url
    product.updated_at = utcnow()
    delete_uploaded_image(old_image, settings)
    add_audit(
        db, actor=actor, action="product.image_uploaded", entity="product", entity_id=product.id
    )
    db.commit()
    product = get_admin_product(db, product.id)
    return serialize_product(product, units_sold_for(db, product.id))


# ---------------------------------------------------------------------------
# Inventario
# ---------------------------------------------------------------------------


@router.post(
    "/inventory/adjust",
    response_model=InventoryMovementOut,
    status_code=status.HTTP_201_CREATED,
    summary="Ajustar stock manualmente",
)
def adjust_inventory(
    payload: InventoryAdjustIn,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> InventoryMovementOut:
    product = db.get(Product, payload.product_id)
    if product is None:
        raise NotFoundError("Producto no encontrado")
    result = db.execute(
        update(Product)
        .where(Product.id == product.id, Product.stock + payload.delta >= 0)
        .values(stock=Product.stock + payload.delta, updated_at=utcnow())
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        available = db.scalar(select(Product.stock).where(Product.id == product.id)) or 0
        raise ConflictError(
            "El ajuste dejaria el stock en negativo",
            details={"product_id": product.id, "available": available, "delta": payload.delta},
        )
    stock_after = db.scalar(select(Product.stock).where(Product.id == product.id)) or 0
    movement = InventoryMovement(
        product_id=product.id,
        delta=payload.delta,
        reason=InventoryReason.ADJUSTMENT,
        created_by=actor.id,
        note=payload.note or "Ajuste manual",
        stock_after=int(stock_after),
    )
    db.add(movement)
    add_audit(
        db,
        actor=actor,
        action="inventory.adjusted",
        entity="product",
        entity_id=product.id,
        detail={"delta": payload.delta, "stock_after": int(stock_after), "note": movement.note},
    )
    db.commit()
    db.refresh(movement)
    movement = db.scalar(
        select(InventoryMovement)
        .options(joinedload(InventoryMovement.product))
        .where(InventoryMovement.id == movement.id)
    )
    if movement is None:
        raise NotFoundError("Movimiento de inventario no encontrado")
    return InventoryMovementOut.model_validate(movement)


@router.get(
    "/inventory/movements",
    response_model=list[InventoryMovementOut],
    summary="Historial de movimientos de inventario",
)
def inventory_movements(
    product_id: int | None = Query(default=None, gt=0),
    limit: int = Query(default=50, ge=1, le=200),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[InventoryMovement]:
    stmt = (
        select(InventoryMovement)
        .options(joinedload(InventoryMovement.product))
        .order_by(InventoryMovement.id.desc())
        .limit(limit)
    )
    if product_id is not None:
        stmt = stmt.where(InventoryMovement.product_id == product_id)
    return list(db.scalars(stmt).all())
