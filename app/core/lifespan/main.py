from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from loguru import logger

from app.core.lifespan.health_checks import run_startup_checks
from app.core.lifespan.jwks_loader import load_jwks
from app.core.lifespan.rsa_loader import load_rsa_keys
from app.core.types import AcuronFastAPI


@asynccontextmanager
async def lifespan(app: AcuronFastAPI) -> AsyncGenerator[None, None]:
    """
    FastAPI lifespan event handler.
    Called once on startup and teardown.
    """
    logger.info("Acuron.AI Backend initializing...")

    # Startup phase
    await load_rsa_keys(app)
    await load_jwks(app)
    await run_startup_checks()

    # Pre-initialize ChatbotService singleton for persistent MCP/HTTP sessions
    # This must happen in the lifespan task context to avoid AnyIO task mismatch
    try:
        from app.bot.chatbot_service import get_chatbot_service_instance
        from app.core.config import get_settings
        settings = get_settings()
        
        # We need a RedisCacheService instance. If it's already in app.state.container, use it.
        redis_service = None
        if hasattr(app.state, "container"):
            redis_service = app.state.container.cache_service()
            
        chatbot_service = await get_chatbot_service_instance(
            db_url=settings.DATABASE_URL,
            redis_service=redis_service,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY.get_secret_value() if settings.AWS_SECRET_ACCESS_KEY else None,
            aws_region=settings.AWS_REGION,
            bedrock_model_id=settings.BEDROCK_MODEL_ID,
            nvidia_api_key=(
                settings.NVIDIA_API_KEY.get_secret_value() if settings.NVIDIA_API_KEY 
                else settings.NVIDIA_NIM_KEY.get_secret_value() if settings.NVIDIA_NIM_KEY 
                else None
            ),
            nvidia_nim_url=settings.NVIDIA_NIM_URL,
            project_id=settings.PROJECT_ID
        )
        await chatbot_service.initialize()
        logger.info("ChatbotService singleton pre-initialized in lifespan")
    except Exception as e:
        logger.error(f"Failed to pre-initialize ChatbotService: {e}")

    # Initialize multi-level cache
    if hasattr(app.state, "container"):
        try:
            redis_client = app.state.container.redis_client()
            from app.infrastructure.cache.multi_level_cache import get_multi_level_cache
            from app.core.config import get_settings

            settings = get_settings()
            cache_service = get_multi_level_cache(settings, redis_client)
            await cache_service.initialize()
            app.state.cache_service = cache_service
            logger.info("Multi-level cache initialized")
        except Exception as e:
            logger.error(f"Failed to initialize cache service: {e}")

    # Start metrics updater
    metrics_updater = None
    if hasattr(app.state, "container") and hasattr(app.state.container, "system"):
        try:
            metrics_updater = app.state.container.system.metrics_updater()
            await metrics_updater.start()
            logger.info("Metrics updater started")
        except Exception as e:
            logger.error(f"Failed to start metrics updater: {e}")

    # Start daily report email scheduler (runs at 11:00 AM CST by default)
    daily_report_scheduler_task = None
    if hasattr(app.state, "container"):
        try:
            from app.core.scheduler.daily_report_emails import daily_report_email_scheduler_loop
            daily_report_scheduler_task = asyncio.create_task(daily_report_email_scheduler_loop(app))
            logger.info("Daily report email scheduler started (runs at configured time, e.g. 11:00 AM CST)")
        except Exception as e:
            logger.warning(f"Could not start daily report email scheduler: {e}")

    logger.success("Acuron.AI Backend started successfully")

    # Yield control back to FastAPI (app now running)
    yield

    # Teardown phase
    logger.info("🧹 Acuron.AI Backend shutting down...")
    if daily_report_scheduler_task is not None:
        try:
            daily_report_scheduler_task.cancel()
            await daily_report_scheduler_task
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error stopping daily report email scheduler: {e}")
    # Stop metrics updater
    if metrics_updater:
        try:
            await metrics_updater.stop()
            logger.info("Metrics updater stopped")
        except Exception as e:
            logger.error(f"Error during metrics updater shutdown: {e}")

    # Shutdown tracing service
    if hasattr(app.state, "tracing_service"):
        try:
            app.state.tracing_service.shutdown()
            logger.info("Tracing service shutdown completed")
        except Exception as e:
            logger.error(f"Error during tracing shutdown: {e}")

    # Shutdown chatbot service
    try:
        from app.bot.chatbot_service import close_chatbot_service_instance
        await close_chatbot_service_instance()
    except Exception as e:
        logger.error(f"Error during chatbot shutdown: {e}")

    # Shutdown cache service
    if hasattr(app.state, "cache_service"):
        try:
            await app.state.cache_service.shutdown()
            logger.info("Cache service shutdown completed")
        except Exception as e:
            logger.error(f"Error during cache shutdown: {e}")

    logger.success("Shutdown complete")
