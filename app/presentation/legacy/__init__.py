"""
Legacy API Compatibility Layer

This module provides backward compatibility for the old framework API endpoints.
It wraps the new API endpoints to maintain compatibility with existing clients.

All endpoints in this module are deprecated and will be removed in a future version.
Clients should migrate to the new API endpoints as documented in API_MIGRATION_MAPPING.md
"""

from fastapi import APIRouter

from .admin_auth import router as admin_auth_router
from .admin_organizations import router as admin_organizations_router

# Main legacy router
router = APIRouter(
    prefix="/v1/admin",
    tags=[" Legacy API (Deprecated)"],
    deprecated=True,
)

# Include legacy routers
router.include_router(admin_auth_router)
router.include_router(admin_organizations_router)

__all__ = ["router"]
