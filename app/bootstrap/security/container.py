"""Security module container — JWT, password, auth services."""
from __future__ import annotations

from typing import Any, Dict, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer

# Type aliases for better type checking and readability
T = TypeVar('T')

@runtime_checkable
class JWKSRegistry(Protocol):
    """Protocol for JWKS registry operations."""
    async def get_jwks(self) -> Dict[str, Any]: ...
    async def get_signing_key(self, kid: str) -> Optional[Dict[str, Any]]: ...

@runtime_checkable
class RSAKeyManager(Protocol):
    """Protocol for RSA key management."""
    async def get_public_key(self) -> str: ...
    async def get_private_key(self) -> str: ...
    async def rotate_keys(self) -> None: ...

@runtime_checkable
class JWTService(Protocol):
    """Protocol for JWT operations."""
    async def create_access_token(self, payload: Dict[str, Any]) -> str: ...
    async def create_refresh_token(self, payload: Dict[str, Any]) -> str: ...
    async def decode_token(self, token: str) -> Dict[str, Any]: ...
    async def verify_token(self, token: str) -> bool: ...

@runtime_checkable
class PasswordService(Protocol):
    """Protocol for password operations."""
    async def hash_password(self, password: str) -> str: ...
    async def verify_password(self, plain_password: str, hashed_password: str) -> bool: ...
    async def validate_password_policy(self, password: str) -> Dict[str, bool]: ...

class SecurityContainer(BaseContainer):
    """Security feature container — wires JWT, password, auth services.
    
    This container provides all security-related dependencies including:
    - JWT token management
    - Password hashing and verification
    - Authentication and authorization services
    - Security utilities and helpers
    
    Dependencies are organized by their role in the application architecture:
    - Repositories: Data access layer
    - Services: Domain services
    - Use Cases: Application-specific operations
    """

    # ========================================================================
    # Module-Specific Dependencies (not in BaseContainer)
    # ========================================================================
    settings = providers.Dependency()
    """Application settings provider.
    
    Expected to provide:
    - SECRET_KEY: Secret key for cryptographic operations
    - ACCESS_TOKEN_EXPIRE_MINUTES: JWT access token expiration time
    - REFRESH_TOKEN_EXPIRE_DAYS: Refresh token expiration time
    - ALGORITHM: JWT signing algorithm
    - PASSWORD_HASH_ITERATIONS: Number of iterations for password hashing
    """

    # ========================================================================
    # Security Services
    # ========================================================================
    jwks_registry = providers.Singleton(
        "app.core.security.jwks.JWKSRegistry"
    )

    key_loader = providers.Singleton(
        "app.core.security.key_loader.KeyLoader",
        settings=settings,
    )

    rsa_key_manager = providers.Singleton(
        "app.core.security.rsa_keys.RSAKeyManager",
        key_loader=key_loader,
        settings=settings,
        jwks_registry=jwks_registry,
    )

    token_blacklist = providers.Singleton(
        "app.core.security.token_blacklist.TokenBlacklist",
        settings=settings,
        redis_client=BaseContainer.redis_client,
    )

    jwt_service = providers.Singleton(
        "app.core.security.jwt_rsa.JWTService",
        rsa_key_manager=rsa_key_manager,
        jwks_registry=jwks_registry,
        settings=settings,
        token_blacklist=token_blacklist,
    )

    password_service = providers.Singleton(
        "app.core.security.password.Argon2PasswordService"
    )

    unified_password_service = password_service

    hybrid_auth_service = providers.Singleton(
        "app.core.security.hybrid_auth.HybridAuthService",
        jwt_manager=jwt_service,
        settings=settings,
    )
    
    # ========================================================================
    # Use Cases
    # ========================================================================
    # Token Management
    create_access_token = providers.Factory(
        'app.application.security.use_cases.tokens.create_access_token.CreateAccessTokenUseCase',
        jwt_service=jwt_service,
        settings=settings,
    )
    """Create a new access token.
    
    Dependencies:
    - jwt_service: For JWT token creation
    - settings: Application settings
    """
    
    create_refresh_token = providers.Factory(
        'app.application.security.use_cases.tokens.create_refresh_token.CreateRefreshTokenUseCase',
        jwt_service=jwt_service,
        settings=settings,
    )
    """Create a new refresh token.
    
    Dependencies:
    - jwt_service: For JWT token creation
    - settings: Application settings
    """
    
    verify_token = providers.Factory(
        'app.application.security.use_cases.tokens.verify_token.VerifyTokenUseCase',
        jwt_service=jwt_service,
    )
    """Verify the validity of a token.
    
    Dependencies:
    - jwt_service: For JWT token verification
    """
    
    # Password Management
    hash_password = providers.Factory(
        'app.application.security.use_cases.passwords.hash_password.HashPasswordUseCase',
        password_service=unified_password_service,
    )
    """Hash a password using the configured hashing algorithm.
    
    Dependencies:
    - password_service: For password hashing
    """
    
    verify_password = providers.Factory(
        'app.application.security.use_cases.passwords.verify_password.VerifyPasswordUseCase',
        password_service=unified_password_service,
    )
    """Verify a password against a hash.
    
    Dependencies:
    - password_service: For password verification
    """
    
    # Authentication
    authenticate_user = providers.Factory(
        'app.application.security.use_cases.auth.authenticate_user.AuthenticateUserUseCase',
        password_service=unified_password_service,
        logger=BaseContainer.logger,
    )
    """Authenticate a user with credentials.
    
    Dependencies:
    - password_service: For password verification
    - logger: Application logger
    """
    
    # Key Management
    rotate_rsa_keys = providers.Factory(
        'app.application.security.use_cases.keys.rotate_rsa_keys.RotateRSAKeysUseCase',
        rsa_key_manager=rsa_key_manager,
        logger=BaseContainer.logger,
    )
    """Rotate RSA keys for JWT signing.
    
    Dependencies:
    - rsa_key_manager: For key rotation
    - logger: Application logger
    """
    
    # ========================================================================
    # Service Layer
    # ========================================================================
    security_service = providers.Factory(
        'app.application.security.services.SecurityService',
        create_access_token=create_access_token,
        create_refresh_token=create_refresh_token,
        verify_token=verify_token,
        hash_password=hash_password,
        verify_password=verify_password,
        authenticate_user=authenticate_user,
        logger=BaseContainer.logger,
    )
    """Security service providing a unified interface for security operations."""
    
    # ========================================================================
    # Compatibility Aliases
    # ========================================================================
    # For backward compatibility
    get_jwks = jwks_registry.provided.get_jwks
    get_public_key = rsa_key_manager.provided.get_public_key
    get_private_key = rsa_key_manager.provided.get_private_key
