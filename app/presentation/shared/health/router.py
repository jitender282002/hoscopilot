from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.infrastructure.db import engine
from app.infrastructure.redis.redis_client import get_redis_client
from .responses import (
    HEALTH_CHECK_RESPONSES,
    HEALTH_CHECK_DB_RESPONSES,
    HEALTH_CHECK_REDIS_RESPONSES,
)

router = APIRouter(tags=["🏥 Health"])


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    responses=HEALTH_CHECK_RESPONSES,
)
async def health_check():
    """Health check endpoint that verifies the service is running."""
    return {"status": "ok", "service": "acuron-ai-backend"}


@router.get(
    "/health/db",
    status_code=status.HTTP_200_OK,
    responses=HEALTH_CHECK_DB_RESPONSES,
)
async def health_check_db():
    """Health check endpoint that verifies database connectivity."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected", "service": "acuron-ai-backend"}
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "error",
                "database": "unavailable",
                "error": str(e),
                "service": "acuron-ai-backend",
            },
        )


@router.get(
    "/health/redis",
    status_code=status.HTTP_200_OK,
    responses=HEALTH_CHECK_REDIS_RESPONSES,
)
async def health_check_redis():
    """Health check endpoint that verifies Redis connectivity."""
    try:
        redis = get_redis_client()
        if not redis.ping():
            raise Exception("Redis ping failed")
        return {"status": "ok", "redis": "connected", "service": "acuron-ai-backend"}
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "error",
                "redis": "unavailable",
                "error": str(e),
                "service": "acuron-ai-backend",
            },
        )
