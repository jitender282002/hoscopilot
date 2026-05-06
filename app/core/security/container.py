"""Container for security-related dependencies.

This module provides a dependency injection container for all security-related services
including JWT management, password hashing, and token blacklisting.
"""
from dependency_injector import containers, providers

from app.core.security.hybrid_auth import HybridAuthService
from app.core.security.jwks import JWKSRegistry
from app.core.security.jwt_rsa import JWTService
from app.core.security.key_loader import KeyLoader
from app.core.security.password import Argon2PasswordService
from app.core.security.rate_limiter import RedisRateLimiter
from app.core.security.rsa_keys import RSAKeyManager
from app.core.security.token_blacklist import TokenBlacklist
from app.core.security.validation import validate_token_request, validate_refresh_token


class SecurityContainer(containers.DeclarativeContainer):
    """Container for security-related dependencies.

    This container provides all security-related services including:
    - JWT token management
    - RSA key management
    - Password hashing and verification
    - Token blacklisting

    Dependencies:
        config: Must provide 'settings' configuration with required security settings
        redis_client: Redis client for token blacklisting
    """

    # Dependencies
    config = providers.DependenciesContainer(
        settings=providers.Configuration("settings")
    )
    redis_client = providers.Dependency()

    # Security services
    key_loader = providers.Singleton(KeyLoader, settings=config.settings)

    # JSON Web Key Set (JWKS) service for key management
    jwks_service = providers.Singleton(
        JWKSRegistry,
        # Add any JWKS-specific configuration here
    )

    # RSA key manager for key generation and rotation
    rsa_key_manager = providers.Singleton(
        RSAKeyManager,
        key_loader=key_loader,
        settings=config.settings,
        jwks_registry=jwks_service,
    )

    # Token blacklist for managing invalidated tokens
    token_blacklist = providers.Singleton(
        TokenBlacklist,
        settings=config.settings,
        redis_client=redis_client,
    )

    # Password hashing and verification service
    password_service = providers.Singleton(Argon2PasswordService)

    # JWT service for token generation and validation
    jwt_service = providers.Singleton(
        JWTService,
        rsa_key_manager=rsa_key_manager,
        jwks_registry=jwks_service,
        settings=config.settings,
        token_blacklist=token_blacklist,
    )

    # Hybrid authentication service (JWT + Cookies)
    hybrid_auth_service = providers.Singleton(
        HybridAuthService, jwt_manager=jwt_service, settings=config.settings
    )

    # Rate limiting service
    rate_limiter = providers.Singleton(
        RedisRateLimiter,
        redis_client=redis_client,
        prefix="security",  # Default prefix, can be overridden via settings
    )

    # Validation functions
    token_validator = providers.Callable(validate_token_request)
    refresh_token_validator = providers.Callable(validate_refresh_token)

    def __init__(self, *args, **kwargs):
        """Initialize security container with dependency validation."""
        super().__init__(*args, **kwargs)
        # Validate required settings
        required_settings = [
            "SECRET_KEY",
            "ACCESS_TOKEN_EXPIRE_MINUTES",
            "REFRESH_TOKEN_EXPIRE_DAYS",
            "ALGORITHM",
            "PASSWORD_HASH_ITERATIONS",
            "RATE_LIMIT_PREFIX",
        ]

        settings = self.config.settings()
        for setting in required_settings:
            if not hasattr(settings, setting):
                raise ValueError(f"Missing required security setting: {setting}")
