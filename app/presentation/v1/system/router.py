from fastapi import APIRouter

from app.presentation.v1.system import cache, tracing, health, contact
from app.presentation.v1.settings import notification_preferences

router = APIRouter(prefix="/system", tags=[" System"])

# Include sub-routers (tags inherited from parent)
router.include_router(cache.router, prefix="/cache")
router.include_router(tracing.router)
router.include_router(health.router)
router.include_router(contact.router)
router.include_router(notification_preferences.router)

