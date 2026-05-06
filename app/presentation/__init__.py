from __future__ import annotations

from fastapi import APIRouter


from .v1 import router as v1_router
from .legacy import router as legacy_router
from app.core.middleware.masking import MaskingRoute

router = APIRouter(
    prefix="/api",
    responses={
        500: {"description": "Internal server error"},
    },
    route_class=MaskingRoute,
)

router.include_router(v1_router)
router.include_router(legacy_router)

__all__ = ["router"]
