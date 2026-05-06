"""Base container — only truly shared infrastructure.

This container provides foundational services used across the application,
including database connections, caching, and core utilities.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, TypeVar

from dependency_injector import containers, providers
from redis.asyncio import Redis as AsyncRedis

# Type variables for better type checking
T = TypeVar("T")
RedisClient = AsyncRedis


@dataclass
class DatabaseConfig:
    """Database configuration settings."""

    url: str
    pool_size: int = 5
    max_overflow: int = 10
    pool_timeout: int = 30
    pool_recycle: int = 3600
    echo: bool = False


from app.infrastructure.db.factory import DBSessionFactory
from app.infrastructure.db import UnitOfWork
from app.domain.org_users.services.permission_validator import PermissionValidator


class BaseContainer(containers.DeclarativeContainer):
    """Base container — only truly shared infrastructure.

    Provides:
    - Configuration (config, logger, settings)
    - Database (session_factory, unit_of_work, db_session_factory)
    - Cache (redis_client)
    - Permission validation (permission_validator)
    - Email service (Dependency, wired by ApplicationContainer)

    Does NOT provide security/business services (use SecurityContainer).
    """

    # Common configuration
    config = providers.Configuration()
    """Application configuration.

    Expected to provide:
    - REDIS_URL: Redis connection URL
    - DATABASE_URL: Database connection URL
    - ENVIRONMENT: Current environment (development, staging, production)
    """

    logger = providers.Dependency(instance_of=object)
    """Logger instance.

    Expected to implement standard logging interface (debug, info, warning, error, critical).
    """

    audit_logger = providers.Dependency(instance_of=object)
    """Audit logger instance.

    Expected to implement log_event(event_type, user_id, details) protocol.
    """

    security_logger = providers.Dependency(instance_of=object)
    """Security logger instance."""

    tracer = providers.Dependency(instance_of=object)
    """Tracer instance."""

    # ------------------------------------------------------------------
    # Database (shared infrastructure)
    # ------------------------------------------------------------------
    db_session_factory: providers.Provider[DBSessionFactory] = providers.Dependency(
        instance_of=DBSessionFactory
    )
    """Database session factory.

    Creates new database sessions. Should be a callable that returns a SQLAlchemy session.
    """

    @staticmethod
    def create_session_factory(db_factory: DBSessionFactory) -> Any:
        """Extract session factory from DBSessionFactory.

        Args:
            db_factory: Instance of DBSessionFactory

        Returns:
            Callable that creates new SQLAlchemy sessions

        Raises:
            RuntimeError: If the session factory cannot be created
        """
        if not hasattr(db_factory, "session_factory"):
            raise RuntimeError(
                "Invalid DBSessionFactory: missing session_factory attribute"
            )
        return db_factory.session_factory

    session_factory = providers.Callable(
        create_session_factory, db_factory=db_session_factory
    )
    """Session factory callable that creates new database sessions."""

    unit_of_work: providers.Provider[UnitOfWork] = providers.Dependency(
        instance_of=UnitOfWork
    )
    """Unit of Work pattern implementation.

    Manages database transactions and session lifecycle.
    """

    # ------------------------------------------------------------------
    # Redis (shared infrastructure)
    # ------------------------------------------------------------------
    @staticmethod
    def create_redis_client(config: Any) -> Optional[RedisClient]:
        """Create async Redis client from config.

        Args:
            config: Configuration object with Redis settings

        Returns:
            AsyncRedis client instance or None if Redis is not configured

        Raises:
            ValueError: If required Redis configuration is missing
        """
        try:
            import redis.asyncio as redis_async
        except ImportError:
            return None

        # Get Redis configuration with type safety
        host = getattr(config, "REDIS_HOST", None)
        port = int(getattr(config, "REDIS_PORT", 6379))
        db = int(getattr(config, "REDIS_DB", 0))

        # Handle password (support for secret management)
        pwd = getattr(config, "REDIS_PASSWORD", None)
        if pwd is not None and hasattr(pwd, "get_secret_value"):
            try:
                pwd = pwd.get_secret_value()
            except Exception as e:
                raise ValueError(f"Failed to retrieve Redis password: {e}")

        # If no host is provided and we're not using a URL, skip Redis
        if not host and not hasattr(config, "REDIS_URL"):
            return None

        try:
            if hasattr(config, "REDIS_URL"):
                return redis_async.from_url(
                    config.REDIS_URL,
                    decode_responses=True,
                    socket_connect_timeout=5.0,
                    socket_keepalive=True,
                    retry_on_timeout=True,
                )

            return redis_async.Redis(
                host=host,
                port=port,
                db=db,
                password=pwd,
                decode_responses=True,
                socket_connect_timeout=5.0,
                socket_keepalive=True,
                retry_on_timeout=True,
            )
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Redis client: {e}")

    redis_client = providers.Singleton(create_redis_client, config=config)
    """Redis client instance.

    Provides async Redis client for caching and pub/sub functionality.
    Returns None if Redis is not configured.
    """

    redis_client_factory = redis_client  # Backward compatibility

    # ------------------------------------------------------------------
    # Configuration aliases
    # ------------------------------------------------------------------
    settings = config  # Alias for backward compatibility
    """Alias for config (deprecated, use config instead)."""

    # ------------------------------------------------------------------
    # Permission validation (shared cross-feature)
    # ------------------------------------------------------------------
    permission_validator = providers.Singleton(
        PermissionValidator,
        session_factory=session_factory,
        logger=logger,
    )
    """Permission validation service.

    Handles authorization checks and permission validation.
    """

    # ------------------------------------------------------------------
    # Business service dependencies (injected by ApplicationContainer)
    # ------------------------------------------------------------------
    email_service: providers.Provider[Any] = providers.Dependency(instance_of=object)
    """Email service for sending emails (SES/SMTP).

    This is a dependency that will be provided by the ApplicationContainer.

    Expected interface:
    - send_email(to: str, subject: str, body: str, is_html: bool = False) -> bool
    - send_template_email(to: str, template_name: str, context: dict) -> bool
    """

    @providers.Singleton
    def _validate_container_dependencies(self) -> None:
        """Validate that all required dependencies are properly configured."""
        if not self.config:
            raise ValueError("Configuration is required")

        if not hasattr(self.config, "DATABASE_URL"):
            raise ValueError("DATABASE_URL is required in configuration")

        if not hasattr(self.config, "ENVIRONMENT"):
            raise ValueError("ENVIRONMENT is required in configuration")

    def __repr__(self) -> str:
        """Return string representation of the container."""
        return f"<{self.__class__.__name__} at {id(self):#x}>"
