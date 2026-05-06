"""Security module initialization.

This module provides security-related functionality including JWT authentication,
password hashing, and token management.

Security Components:
- JWKSRegistry: JSON Web Key Set management
- JWTService: JWT token creation and validation
- Argon2PasswordService: Password hashing and verification
- RSAKeyManager: RSA key pair management
- TokenBlacklist: Token revocation management
- KeyLoader: Key loading utilities
- RateLimiter: Request rate limiting
- Security middleware: Security headers and rate limiting

Note: Authentication dependencies are available from app.core.auth package.
They are NOT re-exported here to avoid circular imports.

Example:
    # For security components:
    from app.core.security import JWTService, Argon2PasswordService, RedisRateLimiter

    # For auth dependencies:
    from app.core.auth import get_current_user, require_admin
"""
from .container import SecurityContainer
from .jwks import JWKSRegistry
from .jwt_rsa import JWTService
from .key_loader import KeyLoader, SettingsProtocol
from .middleware import (
    SecurityHeadersMiddleware,
    RateLimitMiddleware,
    RateLimitExceeded,
)
from .password import Argon2PasswordService
from .rate_limiter import RedisRateLimiter
from .rsa_keys import RSAKeyManager
from .token_blacklist import TokenBlacklist
from .validation import validate_token_request, validate_refresh_token

# Create an instance of the security container
security_container = SecurityContainer()

__all__ = [
    # Core security components
    "Argon2PasswordService",
    "JWKSRegistry",
    "JWTService",
    "RSAKeyManager",
    "TokenBlacklist",
    "KeyLoader",
    "RedisRateLimiter",
    "SettingsProtocol",
    "SecurityContainer",
    "security_container",
    # Middleware
    "SecurityHeadersMiddleware",
    "RateLimitMiddleware",
    "RateLimitExceeded",
    # Validation
    "validate_token_request",
    "validate_refresh_token",
]


# Lazy loading for auth dependencies to avoid circular imports
def __getattr__(name: str):
    """Lazy load auth dependencies to avoid circular imports."""
    auth_exports = {
        "CurrentUser",
        "get_current_user",
        "get_current_user_for_audit",
        "require_authenticated",
        "require_admin",
        "require_superadmin",
        "require_org_member",
        "require_org_admin",
    }

    if name in auth_exports:
        from app.core.auth import dependencies

        return getattr(dependencies, name)

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
