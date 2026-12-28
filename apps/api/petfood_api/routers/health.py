"""Endpoints de salud usados para diagnostico y descubrimiento en la LAN."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends

from ..config import Settings
from ..deps import get_settings
from ..schemas import HealthOut

router = APIRouter(tags=["Sistema"])


@router.get("/health", response_model=HealthOut, summary="Estado del servicio")
def health(settings: Settings = Depends(get_settings)) -> HealthOut:
    return HealthOut(
        status="ok",
        app=settings.app_name,
        version=settings.version,
        time=datetime.now(UTC),
    )
