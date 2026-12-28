"""Catalogo publico y configuracion visible de la tienda."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..deps import get_db
from ..models import StoreConfig
from ..schemas import CategoryOut, ProductOut, ProductPage, StoreConfigOut
from ..services.catalog import (
    get_public_product,
    list_categories,
    list_products,
    serialize_product,
    units_sold_for,
)

router = APIRouter(tags=["Catalogo publico"])


@router.get("/categories", response_model=list[CategoryOut], summary="Categorias activas")
def public_categories(db: Session = Depends(get_db)) -> list[CategoryOut]:
    return list_categories(db, active_only=True)


@router.get("/products", response_model=ProductPage, summary="Listar catalogo publico")
def public_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    q: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=100),
    on_sale: bool | None = Query(default=None),
    featured: bool | None = Query(default=None),
    sort: Literal["newest", "price_asc", "price_desc", "name"] = Query(default="newest"),
    db: Session = Depends(get_db),
) -> ProductPage:
    return list_products(
        db,
        page=page,
        page_size=page_size,
        q=q,
        category_slug=category,
        on_sale=on_sale,
        featured=featured,
        sort=sort,
    )


@router.get("/products/{identifier}", response_model=ProductOut, summary="Detalle de producto")
def public_product(identifier: str, db: Session = Depends(get_db)) -> ProductOut:
    product = get_public_product(db, identifier)
    return serialize_product(product, units_sold_for(db, product.id))


@router.get("/settings/public", response_model=StoreConfigOut, summary="Configuracion publica")
def public_settings(db: Session = Depends(get_db)) -> StoreConfigOut:
    config = db.get(StoreConfig, 1)
    if config is None:
        config = StoreConfig()
    return StoreConfigOut.model_validate(config)
