import warnings

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

# Suppress SyntaxWarning from device_detector
warnings.filterwarnings("ignore", category=SyntaxWarning, module="device_detector")

from app.bootstrap.application import ApplicationContainer
from app.core import AppException
from app.core.config import Settings, get_settings
from app.core.exception_handlers import (
    app_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    unhandled_exception_handler,
)
from app.core.lifespan import lifespan
from app.core.logging import setup_logging
from pathlib import Path
from app.core.middleware import limiter, SecurityHeadersMiddleware
from app.core.tracing import TracingMiddleware
from app.core.tracing.tracing_service import get_tracing_service
from app.core.middleware.logging_middleware import LoggingMiddleware
from app.core.types import AcuronFastAPI
from app.presentation import router as presentation_api
from app.presentation.v1.system.health import router as health_router


def setup_middleware(application: AcuronFastAPI) -> None:
    """Configure all application middleware."""

    # Settings (NOT from DI—loaded before DI)
    settings: Settings = application.state.settings

    # Initialize tracing service using singleton pattern
    tracing_service = get_tracing_service(settings)
    if not tracing_service.is_initialized():
        tracing_service.initialize()
    application.state.tracing_service = tracing_service

    # Add logging middleware (runs first)
    application.add_middleware(
        LoggingMiddleware,
        include_payload=settings.LOGGING_INCLUDE_PAYLOAD,
    )

    # Add tracing middleware
    if settings.TRACING_ENABLED:
        application.add_middleware(
            TracingMiddleware,
            tracing_service=tracing_service,
            include_payload=settings.TRACING_INCLUDE_PAYLOADS,
            include_headers=settings.TRACING_INCLUDE_HEADERS,
        )

    # RBAC middleware (Note: RBACMiddleware might still be BaseHTTPMiddleware, 
    # but let's see if TRACING is the one causing issue too)
    from app.core.middleware import AuthContextMiddleware, RBACMiddleware

    application.add_middleware(RBACMiddleware)

    # Authentication context middleware
    application.add_middleware(AuthContextMiddleware)

    # Security headers
    application.add_middleware(SecurityHeadersMiddleware, settings=settings)

    # CORS (CORSMiddleware is already pure ASGI/Starlette)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset",
        ],
    )

    # Rate limiter
    application.state.limiter = limiter


def create_app() -> AcuronFastAPI:
    """Application factory — creates and configures the FastAPI app."""

    # Load environment variables into Settings
    settings = get_settings()  # Get singleton settings instance

    # Initialize logging with settings
    log_dir = (
        Path(settings.LOG_DIR)
        if hasattr(settings, "LOG_DIR") and settings.LOG_DIR
        else None
    )

    # Configure app-level logging (without hijacking standard output)
    setup_logging(
        debug=settings.DEBUG,
        log_level=settings.LOG_LEVEL,
        log_dir=log_dir,
        max_size_mb=getattr(settings, "LOG_MAX_SIZE_MB", 100),
        retention_days=getattr(settings, "LOG_RETENTION_DAYS", 30),
    )

    # Initialize DI container
    app_container = ApplicationContainer()

    # Pass env vars → DI config provider
    app_container.config.from_dict(settings.model_dump())

    app_container.wire(packages=["app.presentation", "app.core", "app.bot"])

    # FastAPI app
    application = AcuronFastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description="Acuron.AI Backend – Health Platform",
        lifespan=lifespan,
        debug=settings.DEBUG,
        swagger_ui_parameters={"persistAuthorization": True},
    )

    # Attach container + settings to state
    application.state.container = app_container
    application.state.settings = settings
    application.state.rsa_key_manager = (
        app_container.security_container.rsa_key_manager()
    )
    application.state.jwks_service = app_container.security_container.jwks_registry()

    # Middleware
    setup_middleware(application)

    # Register exception handlers (order matters - most specific first)
    application.add_exception_handler(AppException, app_exception_handler)
    application.add_exception_handler(HTTPException, http_exception_handler)
    application.add_exception_handler(
        RequestValidationError, validation_exception_handler
    )
    # Add specific handlers for common exceptions
    application.add_exception_handler(ValueError, unhandled_exception_handler)
    application.add_exception_handler(PermissionError, unhandled_exception_handler)
    application.add_exception_handler(RuntimeError, unhandled_exception_handler)
    # Generic fallback handler (must be last)
    application.add_exception_handler(Exception, unhandled_exception_handler)

    # Routers
    application.include_router(presentation_api)
    # Add root-level health endpoint for Docker health checks
    application.include_router(health_router)

    # Bot router (optional - only include if dependencies are available)
    try:
        from app.bot.router import router as bot_router
        application.include_router(bot_router)
    except ImportError as e:
        import logging
        logging.getLogger(__name__).warning(f"Bot router not available: {e}. Continuing without bot functionality.")

    return application
