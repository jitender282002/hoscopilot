from __future__ import annotations

from typing import Tuple, Optional

from fastapi import APIRouter
from loguru import logger
from redis.exceptions import (
    ConnectionError as RedisConnectionError,
    TimeoutError as RedisTimeoutError,
    RedisError,
)
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, DBAPIError

from app.core.config import Settings
from app.infrastructure.db.engine import get_engine, engine
from app.infrastructure.redis.redis_client import get_redis_client

router = APIRouter(tags=["🏥 Health"])


async def check_database_health_async() -> Tuple[bool, Optional[str]]:
    """Async DB check – used during FastAPI lifespan startup"""
    try:
        logger.info("Validating database connection (async)...")
        engine = get_engine()
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        logger.success("Database connection validated (async)")
        return True, None
    except (OperationalError, DBAPIError) as exc:
        error_msg = f"Database unreachable: {exc.__class__.__name__}: {exc}"
        logger.critical(error_msg)
        return False, error_msg
    except Exception as exc:
        error_msg = f"Unexpected DB error: {exc}"
        logger.critical(error_msg)
        return False, error_msg


def check_database_health_sync() -> Tuple[bool, Optional[str]]:
    """Sync DB check – safe to call from threads or sync monitoring services"""
    try:
        logger.info("Validating database connection (sync)...")
        sync_engine = engine.sync_engine
        with sync_engine.begin() as conn:
            conn.execute(text("SELECT 1"))
        logger.success("Database connection validated (sync)")
        return True, None
    except (OperationalError, DBAPIError) as exc:
        error_msg = f"Database unreachable (sync): {exc}"
        logger.critical(error_msg)
        return False, error_msg
    except Exception as exc:
        error_msg = f"Unexpected DB error (sync): {exc}"
        logger.critical(error_msg)
        return False, error_msg


async def check_redis_health() -> Tuple[bool, Optional[str]]:
    """Redis check – works with your async RedisClient. Returns (True, None) if Redis is not configured."""
    try:
        settings = Settings()
        # Check if Redis is configured
        if not hasattr(settings, "REDIS_HOST") or not settings.REDIS_HOST:
            logger.info("Redis not configured - skipping Redis health check")
            return True, None  # Redis is optional, so return True if not configured
        
        logger.info("Validating Redis connection...")
        client = get_redis_client(settings)
        if client is None:
            logger.info("Redis client not available - skipping Redis health check")
            return True, None  # Redis is optional
        
        if not await client.ping():
            raise RedisError("Redis ping returned False")
        logger.success("Redis connection validated")
        return True, None
    except (RedisConnectionError, RedisTimeoutError, RedisError) as exc:
        error_msg = f"Redis unavailable: {exc.__class__.__name__}: {exc}"
        logger.warning(error_msg)  # Changed from critical to warning
        return True, error_msg  # Return True to make Redis optional
    except Exception as exc:
        error_msg = f"Unexpected Redis error: {exc}"
        logger.warning(error_msg)  # Changed from critical to warning
        return True, error_msg  # Return True to make Redis optional


async def run_startup_checks() -> None:
    """
    Critical startup validation – fails fast if anything is wrong.
    Called from lifespan → crashes application on failure (correct behavior).
    
    Note: Redis is optional - if Redis is unavailable, the server will still start
    but with limited functionality (caching, real-time features disabled).
    """
    logger.info("Running pre-flight startup checks...")

    db_ok, db_err = await check_database_health_async()
    redis_ok, redis_err = await check_redis_health()

    checks = [
        ("Database", (db_ok, db_err)),
        ("Redis", (redis_ok, redis_err)),  # Redis is optional - won't fail startup
    ]

    # Only fail on critical components (Database is required, Redis is optional)
    critical_failures = [name for name, (ok, err) in checks if not ok and name == "Database"]
    
    # Log warnings for optional components
    optional_warnings = [name for name, (ok, err) in checks if not ok and name != "Database"]
    if optional_warnings:
        for name in optional_warnings:
            for check_name, (_, err) in checks:
                if check_name == name and err:
                    logger.warning(f"Optional component {name} unavailable: {err}")

    if critical_failures:
        logger.critical(f"Startup failed! Unhealthy critical components: {', '.join(critical_failures)}")
        for name, (_, err) in checks:
            if err and name in critical_failures:
                logger.critical(f"  → {name}: {err}")
        raise RuntimeError(f"Startup aborted: {', '.join(critical_failures)} unhealthy")

    logger.success("All startup checks passed – Acuron.AI is ready!")


# =============================================================================
# 🌐 HTTP endpoints
# =============================================================================


@router.get("/health")
async def health() -> dict:
    """Simple liveness check — application is running."""
    return {"status": "ok"}


@router.get("/live")
async def live() -> dict:
    """Liveness probe (K8s): don't include heavy checks."""
    return {"status": "alive"}


@router.get("/ready")
async def ready() -> dict:
    """Readiness probe (K8s + load balancers): do dependency checks."""
    db_ok, _ = await check_database_health_async()
    redis_ok, _ = await check_redis_health()

    ready_state = db_ok and redis_ok

    return {
        "ready": ready_state,
        "database": db_ok,
        "redis": redis_ok,
    }
