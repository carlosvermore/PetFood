"""Utilidades para generar slugs legibles y unicos."""

from __future__ import annotations

import unicodedata

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Category, Product


def slugify(value: str, fallback: str = "item") -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    cleaned = []
    previous_dash = False
    for char in ascii_text:
        if char.isalnum():
            cleaned.append(char)
            previous_dash = False
        elif not previous_dash:
            cleaned.append("-")
            previous_dash = True
    slug = "".join(cleaned).strip("-")
    return slug or fallback


def unique_category_slug(db: Session, base: str, exclude_id: int | None = None) -> str:
    return _unique_slug(db, Category, base, exclude_id)


def unique_product_slug(db: Session, base: str, exclude_id: int | None = None) -> str:
    return _unique_slug(db, Product, base, exclude_id)


def _unique_slug(
    db: Session, model: type[Category] | type[Product], base: str, exclude_id: int | None
) -> str:
    candidate = base
    suffix = 2
    while True:
        stmt = select(model.id).where(model.slug == candidate)
        if exclude_id is not None:
            stmt = stmt.where(model.id != exclude_id)
        if db.scalar(stmt) is None:
            return candidate
        candidate = f"{base}-{suffix}"
        suffix += 1
