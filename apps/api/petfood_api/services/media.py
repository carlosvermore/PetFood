"""Gestion segura de imagenes de producto."""

from __future__ import annotations

import uuid
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from ..config import Settings
from ..errors import BadRequestError

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_DIMENSION = 1200
MAX_PIXELS = 25_000_000  # limite propio ademas del DecompressionBombError de Pillow
UPLOAD_URL_PREFIX = "/media/uploads/products/"


def save_product_image(content: bytes, content_type: str | None, settings: Settings) -> str:
    if not content:
        raise BadRequestError("El archivo esta vacio")
    if len(content) > settings.max_upload_bytes:
        raise BadRequestError("La imagen supera el tamano maximo permitido (2 MB)")
    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise BadRequestError("Formato no permitido. Usa JPG, PNG o WebP.")
    try:
        with Image.open(BytesIO(content)) as probe:
            probe.verify()
        with Image.open(BytesIO(content)) as image:
            if image.width * image.height > MAX_PIXELS:
                raise BadRequestError("La imagen es demasiado grande (maximo 25 megapixeles)")
            image.load()
            # Nota de seguridad: no se usa PIL.ImageMath; la imagen se re-codifica siempre a
            # JPEG RGB, lo que neutraliza el aviso CVE-2026-137940 de Pillow (ImageMath).
            normalized = ImageOps.exif_transpose(image).convert("RGB")
            normalized.thumbnail((MAX_DIMENSION, MAX_DIMENSION), Image.Resampling.LANCZOS)
            target_dir = settings.uploads_dir / "products"
            target_dir.mkdir(parents=True, exist_ok=True)
            filename = f"{uuid.uuid4().hex}.jpg"
            target = target_dir / filename
            normalized.save(target, format="JPEG", quality=85, optimize=True)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise BadRequestError("El archivo no es una imagen valida") from exc
    return f"{UPLOAD_URL_PREFIX}{filename}"


def delete_uploaded_image(image_url: str | None, settings: Settings) -> None:
    if not image_url or not image_url.startswith(UPLOAD_URL_PREFIX):
        return
    filename = Path(image_url.removeprefix(UPLOAD_URL_PREFIX)).name
    if not filename or filename != image_url.removeprefix(UPLOAD_URL_PREFIX):
        return
    target = settings.uploads_dir / "products" / filename
    try:
        target.resolve().relative_to((settings.uploads_dir / "products").resolve())
    except ValueError:
        return
    target.unlink(missing_ok=True)
