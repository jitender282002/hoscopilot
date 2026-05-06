from fastapi import APIRouter

from app.core.lifespan.health_checks import (
    check_database_health_async,
    check_redis_health,
)

router = APIRouter()


@router.get("/health", include_in_schema=False)
async def health():
    return {"status": "ok"}


@router.get("/live", include_in_schema=False)
async def live():
    return {"status": "alive"}


@router.get("/ready", include_in_schema=False)
async def ready():
    db_ok, _ = await check_database_health_async()
    redis_ok, _ = await check_redis_health()

    return {
        "ready": db_ok and redis_ok,
        "database": db_ok,
        "redis": redis_ok,
    }
