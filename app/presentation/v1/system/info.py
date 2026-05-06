from fastapi import APIRouter
from app.core.config import get_settings

router = APIRouter()

@router.get("/info", include_in_schema=True)
async def get_system_info():
    settings = get_settings()
    return {
        "version": settings.VERSION,
        "environment": settings.ENV,
        "name": settings.PROJECT_NAME
    }
