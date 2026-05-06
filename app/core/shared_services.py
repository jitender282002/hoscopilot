"""
DEPRECATED MODULE: Legacy global singleton patterns

This module contains legacy code from before the DI container architecture was implemented.

Migration Guide:
- For password hashing: Use Argon2PasswordService via DI container
- For JWT operations: Use JWTService via DI container
- For email: Use EmailService via DI container (from email_factory)

All services should be injected through dependency_injector containers.
See app/bootstrap/application.py for proper DI wiring.
"""
from __future__ import annotations

import logging
import warnings
from types import SimpleNamespace
from typing import Any, Optional

from passlib.context import CryptContext

# Shared service singletons (lazy init) - DEPRECATED
_password_ctx: Optional[CryptContext] = None
_jwt_manager: Any = None
_email_service: Any = None
_notification_service: Any = None

logger = logging.getLogger(__name__)


def get_password_hasher() -> CryptContext:
    """DEPRECATED: Use Argon2PasswordService via DI container instead.

    This function uses bcrypt, but the application standard is Argon2.
    Use app.core.security.password.Argon2PasswordService instead.
    """
    warnings.warn(
        "get_password_hasher() is deprecated. Use Argon2PasswordService via DI container instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    global _password_ctx
    if _password_ctx is None:
        # bcrypt recommended
        _password_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
    return _password_ctx


def hash_password(password: str) -> str:
    """DEPRECATED: Use Argon2PasswordService.hash() via DI container instead."""
    warnings.warn(
        "hash_password() is deprecated. Use Argon2PasswordService.hash() via DI container instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    return get_password_hasher().hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """DEPRECATED: Use Argon2PasswordService.verify() via DI container instead."""
    warnings.warn(
        "verify_password() is deprecated. Use Argon2PasswordService.verify() via DI container instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    try:
        return get_password_hasher().verify(password, hashed)
    except Exception:
        logger.exception("Password verification failed")
        return False


# JWT manager factory / accessor
def init_jwt_manager(factory_callable, *args, **kwargs) -> None:
    """
    Initialize shared JWT manager.

    factory_callable: a callable that returns a JWTService instance (e.g. JWTService)
    *args, **kwargs: passed to factory_callable
    """
    global _jwt_manager
    if _jwt_manager is None:
        try:
            _jwt_manager = factory_callable(*args, **kwargs)
        except Exception:
            logger.exception("Failed to initialize JWT manager")
            _jwt_manager = None


def get_jwt_manager():
    """Return shared JWT manager (or None if not initialized).

    Prefer retrieving via DI container (see attach_to_container). Using this
    global fallback is supported for backwards compatibility but will emit a
    RuntimeWarning to encourage explicit DI wiring.
    """
    global _jwt_manager
    if _jwt_manager is None:
        warnings.warn(
            "get_jwt_manager() is using global fallback. Prefer injecting JWT manager via DI container (attach_to_container).",
            RuntimeWarning,
        )
    return _jwt_manager



# Email service - DEPRECATED: Use DI container instead
# The proper EmailService Protocol is defined in app/domain/admin_users/services/email_service.py
# The implementation is in app/infrastructure/email/email_service.py (SESEmailService)
# Use the factory in app/infrastructure/email/email_factory.py to create instances

def init_email_service(settings: Any, boto3_client: Optional[Any] = None) -> None:
    """DEPRECATED: Initialize email service via DI container instead.

    This function is kept for backward compatibility but should not be used.
    Use dependency injection through ApplicationContainer.email_service instead.
    """
    warnings.warn(
        "init_email_service() is deprecated. Use DI container (ApplicationContainer.email_service) instead.",
        DeprecationWarning,
        stacklevel=2,
    )


def get_email_service() -> Optional[Any]:
    """DEPRECATED: Return email service via DI container instead.

    This function is kept for backward compatibility but should not be used.
    Use dependency injection through ApplicationContainer.email_service instead.
    """
    warnings.warn(
        "get_email_service() is deprecated. Use DI container (ApplicationContainer.email_service) instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    return None



# Simple Notification service (Redis pub/sub or in-process fallback)
class NotificationService:
    """Send notifications (Redis publish or in-process fallback)."""

    def __init__(self, settings: Any, redis_client: Optional[Any] = None):
        self._settings = settings
        self._redis = redis_client
        if self._redis is None:
            try:
                self._redis = None  # keep lazy instantiation
            except Exception:
                self._redis = None

    async def send_notification(self, channel: str, payload: dict) -> bool:
        """Publish notification to Redis channel or log if unavailable."""
        try:
            if self._redis:
                await self._redis.publish(channel, str(payload))
                return True
            else:
                logger.info("Notification [%s]: %s", channel, payload)
                return True
        except Exception:
            logger.exception("Failed to send notification to %s", channel)
            return False


def init_notification_service(settings: Any, redis_client: Optional[Any] = None) -> None:
    """Initialize shared notification service."""
    global _notification_service
    if _notification_service is None:
        _notification_service = NotificationService(settings, redis_client=redis_client)


def get_notification_service() -> Optional[NotificationService]:
    """Return the shared notification service instance (or None).

    Prefer DI injection (container.notification_service). This global fallback exists
    for backward compatibility but will warn when used.
    """
    global _notification_service
    if _notification_service is None:
        warnings.warn(
            "get_notification_service() is using global fallback. Prefer injecting NotificationService via DI container (attach_to_container).",
            RuntimeWarning,
        )
    return _notification_service


# New helper: prefer provider from container, else fallback getter
def get_provider_or_fallback(container: Optional[object], provider_attr: str, fallback_getter):
    """Return instance from container provider or fallback singleton.

    - container: dependency-injector container instance (or None)
    - provider_attr: attribute name on container (e.g., 'jwt_manager' or 'email_service')
    - fallback_getter: callable returning the fallback singleton (e.g., get_jwt_manager)
    """
    # If container is provided and has attribute that is a provider, resolve it
    if container is not None:
        provider = getattr(container, provider_attr, None)
        if provider is not None:
            try:
                # dependency-injector providers have .provide / .__call__ - try resolve safely
                instance = provider() if callable(provider) else provider
                return instance
            except Exception:
                # If provider resolution fails, log and fall back
                logger.debug(f"Failed to resolve provider '{provider_attr}' from container; falling back", exc_info=True)
    # Fallback to global singleton (with warning)
    return fallback_getter()


def init_shared_services(
    settings: Any,
    jwt_factory: Optional[Any] = None,
    jwt_factory_args: Optional[tuple] = None,
    jwt_factory_kwargs: Optional[dict] = None,
    boto3_client: Optional[Any] = None,
    redis_client: Optional[Any] = None,
) -> None:
    """
    Initialize all shared services in a safe, idempotent manner.

    - jwt_factory: callable that returns a JWT manager (e.g. JWTService)
    - jwt_factory_args / kwargs: passed to jwt_factory
    """
    jwt_factory_args = jwt_factory_args or ()
    jwt_factory_kwargs = jwt_factory_kwargs or {}
    if jwt_factory:
        try:
            init_jwt_manager(jwt_factory, *jwt_factory_args, **jwt_factory_kwargs)
        except Exception:
            logger.exception("Failed to initialize JWT manager via jwt_factory")

    try:
        init_email_service(settings, boto3_client=boto3_client)
    except Exception:
        logger.exception("Failed to initialize email service")

    try:
        init_notification_service(settings, redis_client=redis_client)
    except Exception:
        logger.exception("Failed to initialize notification service")

# New: optional DI provider factories to register services into dependency-injector container
try:
    from dependency_injector import providers  # type: ignore
except Exception:
    providers = None  # type: ignore


def make_password_hasher_provider():
    """Return a dependency-injector provider for a shared CryptContext (bcrypt)."""
    if providers is None:
        raise RuntimeError("dependency-injector not available")
    return providers.Singleton(CryptContext, schemes=["bcrypt"], deprecated="auto")


def make_jwt_manager_provider(factory_callable, *args, **kwargs):
    """Return a provider that will create the JWT manager (factory_callable must be callable)."""
    if providers is None:
        raise RuntimeError("dependency-injector not available")
    if not callable(factory_callable):
        raise ValueError("factory_callable must be callable")
    return providers.Singleton(factory_callable, *args, **kwargs)


def make_email_service_provider(settings_provider, boto3_client_provider: Optional[Any] = None):
    """Return a provider for EmailService. settings_provider can be a provider or settings instance."""
    if providers is None:
        raise RuntimeError("dependency-injector not available")
    return providers.Singleton(EmailService, settings_provider, boto3_client=boto3_client_provider)


def make_notification_service_provider(settings_provider, redis_client_provider: Optional[Any] = None):
    """Return a provider for NotificationService."""
    if providers is None:
        raise RuntimeError("dependency-injector not available")
    return providers.Singleton(NotificationService, settings_provider, redis_client=redis_client_provider)


# New: small wrapper that registers providers but also returns a SimpleNamespace of providers
def attach_to_container(container, *, settings_provider=None, jwt_factory=None, jwt_args=(), jwt_kwargs=None, boto3_client_provider=None, redis_client_provider=None):
    """
    Attach shared-service providers to a dependency-injector container.

    Usage (recommended DI-first approach):
      - In your ApplicationContainer definition, call this helper and then
        inject container.password_hasher / container.jwt_manager etc. into modules.

    Example:
        from app.core.shared_services import attach_to_container
        attach_to_container(application_container,
                            settings_provider=application_container.config,
                            jwt_factory=JWTService,
                            jwt_args=(rsa_mgr, jwks_registry, settings),
                            boto3_client_provider=None,
                            redis_client_provider=redis_provider)

    After calling this, prefer resolving instances via:
        jwt_mgr = get_provider_or_fallback(application_container, 'jwt_manager', get_jwt_manager)

    Backwards compatibility:
      - If dependency-injector isn't installed or attach_to_container is not called,
        modules can still call get_jwt_manager/get_email_service/get_notification_service
        (a RuntimeWarning will be emitted).
    """
    jwt_kwargs = jwt_kwargs or {}
    if providers is None:
        logger.warning("dependency-injector not installed; attach_to_container is a no-op")
        return

    # Attach password hasher
    try:
        container.password_hasher = make_password_hasher_provider()
    except Exception:
        logger.exception("Failed to create password_hasher provider")

    # Attach jwt manager provider if requested
    if jwt_factory:
        try:
            container.jwt_manager = make_jwt_manager_provider(jwt_factory, *jwt_args, **(jwt_kwargs or {}))
        except Exception:
            logger.exception("Failed to create jwt_manager provider")

    # Attach email service provider
    if settings_provider is not None:
        if not hasattr(container, "email_service"):
            try:
                container.email_service = make_email_service_provider(settings_provider, boto3_client_provider)
            except Exception:
                logger.exception("Failed to create email_service provider")

    # Attach notification provider
    if settings_provider is not None:
        if not hasattr(container, "notification_service"):
            try:
                container.notification_service = make_notification_service_provider(settings_provider, redis_client_provider)
            except Exception:
                logger.exception("Failed to create notification_service provider")

    # Return a lightweight namespace with provider references for convenience (non-breaking)
    try:
        pr = SimpleNamespace(
            password_hasher=getattr(container, "password_hasher", None),
            jwt_manager=getattr(container, "jwt_manager", None),
            email_service=getattr(container, "email_service", None),
            notification_service=getattr(container, "notification_service", None),
        )
        return pr
    except Exception:
        return None


def register_with_application_container(container):
    """
    Register shared-service providers into the project's ApplicationContainer.

    Intended usage (call once during bootstrap / container wiring, e.g. in
    app/bootstrap/application.py after ApplicationContainer is constructed):

        from app.core.shared_services import register_with_application_container
        pr = register_with_application_container(application_container)
        # Optionally inspect pr.jwt_manager / pr.email_service providers

    This helper:
      - Looks for common provider names on the container:
          container.config (settings provider)
          container.redis_client (optional)
          container.boto3_client (optional)
      - Calls attach_to_container(...) to register providers in a safe way.
      - Returns a SimpleNamespace containing provider references (or None on failure).

    Non-breaking:
      - If dependency-injector is not installed or container doesn't have expected attributes,
        the function logs and returns None. Existing global fallbacks remain available.
    """
    try:
        settings_provider = getattr(container, "config", None)
        # commonly a provider; pass-through is acceptable
        boto3_provider = getattr(container, "boto3_client", None)
        redis_provider = getattr(container, "redis_client", None)

        # Typical JWT factory: your JWTService class or factory function.
        # We do not assume a particular RSA manager here; pass None to attach_to_container and let the caller wire jwt_manager provider explicitly if needed.
        pr = attach_to_container(
            container,
            settings_provider=settings_provider,
            jwt_factory=None,  # prefer explicit jwt provider wiring in container if required
            jwt_args=(),
            jwt_kwargs={},
            boto3_client_provider=boto3_provider,
            redis_client_provider=redis_provider,
        )

        # If the container already exposes a jwt_manager provider, preserve it.
        # Return the provider namespace (or None)
        return pr
    except Exception:
        logger.exception("Failed to register shared services with application container")
        return None

# End of file
