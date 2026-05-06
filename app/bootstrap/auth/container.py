"""Authentication module container — handles user authentication and authorization."""
from __future__ import annotations

from typing import Any, Dict, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.domain.auth.entities import UserIdentity

# Type aliases for better type checking and readability
T = TypeVar('T')

@runtime_checkable
class UserRepository(Protocol):
    """Protocol for user repository operations."""
    async def get_by_email(self, email: str) -> Optional[UserIdentity]: ...
    async def get_by_id(self, user_id: str) -> Optional[UserIdentity]: ...
    async def update_last_login(self, user_id: str) -> None: ...

@runtime_checkable
class PasswordResetRepository(Protocol):
    """Protocol for password reset operations."""
    async def create_reset_token(self, email: str) -> str: ...
    async def validate_reset_token(self, token: str) -> Optional[Dict[str, Any]]: ...
    async def invalidate_reset_token(self, token: str) -> None: ...

@runtime_checkable
class AuthService(Protocol):
    """Protocol for Auth service operations."""
    async def login_user(self, *args: Any, **kwargs: Any) -> Any: ...
    async def refresh_token(self, *args: Any, **kwargs: Any) -> Any: ...
    async def revoke_token(self, *args: Any, **kwargs: Any) -> Any: ...
    async def request_password_reset(self, *args: Any, **kwargs: Any) -> Any: ...
    async def reset_password(self, *args: Any, **kwargs: Any) -> Any: ...
    async def terminate_other_sessions(self, *args: Any, **kwargs: Any) -> Any: ...

class AuthContainer(BaseContainer):
    """Authentication feature container — handles user authentication and authorization.

    This container provides all authentication-related dependencies including:
    - User authentication (login/logout)
    - Password reset flows
    - Token management
    - Session management

    Dependencies are organized by their role in the application architecture:
    - Repositories: Data access layer
    - Services: Domain services (from SecurityContainer)
    - Use Cases: Application-specific operations
    """

    # ========================================================================
    # Module-Specific Dependencies (not in BaseContainer)
    # ========================================================================
    security = providers.DependenciesContainer()
    """Security container providing security-related services.

    Expected to provide:
    - jwt_service: For JWT token operations
    - password_service: For password hashing/verification
    - security_service: Unified security operations
    """

    settings = providers.Dependency()
    """Application settings provider.

    Expected to provide:
    - ACCESS_TOKEN_EXPIRE_MINUTES: JWT access token expiration time
    - REFRESH_TOKEN_EXPIRE_DAYS: Refresh token expiration time
    - PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: Password reset token expiration
    - FRONTEND_URL: Base URL for frontend (password reset links)
    """

    # ========================================================================
    # Repositories
    # ========================================================================
    user_repository = providers.Dependency(instance_of=UserRepository)
    """User repository for authentication-related user operations.

    Handles:
    - User lookup by email/ID
    - Login tracking
    - Account status verification
    """

    password_reset_repository = providers.Dependency(instance_of=PasswordResetRepository)
    """Password reset repository for managing password reset tokens.

    Handles:
    - Token generation and validation
    - Token expiration and invalidation
    - Secure token storage
    """

    # ========================================================================
    # Use Cases
    # ========================================================================
    # Authentication
    login_user = providers.Factory(
        'app.application.auth.use_cases.login.LoginUserUseCase',
        user_repository=user_repository,
        security_service=security.security_service,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )
    """Authenticate a user with credentials.

    Dependencies:
    - user_repository: For user lookup
    - security_service: For password verification and token generation
    - unit_of_work: For transaction management
    - logger: For logging authentication attempts
    """

    # Token Management
    refresh_token = providers.Factory(
        'app.application.auth.use_cases.tokens.RefreshTokenUseCase',
        user_repository=user_repository,
        security_service=security.security_service,
        logger=BaseContainer.logger,
    )
    """Refresh an access token using a refresh token.

    Dependencies:
    - user_repository: For user lookup
    - security_service: For token validation and generation
    - logger: For logging token refresh attempts
    """

    revoke_token = providers.Factory(
        'app.application.auth.use_cases.tokens.RevokeTokenUseCase',
        security_service=security.security_service,
        logger=BaseContainer.logger,
    )
    """Revoke a JWT token.

    Dependencies:
    - security_service: For token invalidation
    - logger: For logging revocation events
    """

    # Password Reset
    request_password_reset = providers.Factory(
        'app.application.auth.use_cases.password.RequestPasswordResetUseCase',
        user_repository=user_repository,
        password_reset_repository=password_reset_repository,
        email_service=BaseContainer.email_service,
        unit_of_work=BaseContainer.unit_of_work,
        settings=settings,
        logger=BaseContainer.logger,
    )
    """Initiate a password reset request.

    Dependencies:
    - user_repository: For user lookup
    - password_reset_repository: For token management
    - email_service: For sending reset emails
    - settings: For configuration values
    - logger: For logging reset requests
    """

    reset_password = providers.Factory(
        'app.application.auth.use_cases.password.ResetPasswordUseCase',
        user_repository=user_repository,
        password_reset_repository=password_reset_repository,
        security_service=security.security_service,
        unit_of_work=BaseContainer.unit_of_work,
        settings=settings,
        logger=BaseContainer.logger,
    )
    """Complete a password reset using a valid token.

    Dependencies:
    - user_repository: For updating user password
    - password_reset_repository: For token validation
    - security_service: For password hashing
    - unit_of_work: For transaction management
    - settings: For configuration values
    - logger: For logging password resets
    """

    # Session Management
    terminate_other_sessions = providers.Factory(
        'app.application.auth.use_cases.sessions.TerminateOtherSessionsUseCase',
        security_service=security.security_service,
        logger=BaseContainer.logger,
    )
    """Terminate all active sessions for the current user except the current one.

    Dependencies:
    - security_service: For session invalidation
    - logger: For logging session termination
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    auth_service = providers.Factory(
        'app.application.auth.services.AuthService',
        login_user=login_user,
        refresh_token=refresh_token,
        revoke_token=revoke_token,
        request_password_reset=request_password_reset,
        reset_password=reset_password,
        terminate_other_sessions=terminate_other_sessions,
        logger=BaseContainer.logger,
    )
    """Authentication service providing a unified interface for auth operations."""

    # ========================================================================
    # Compatibility Aliases
    # ========================================================================
    # For backward compatibility
    login_use_case = login_user
    request_password_reset_use_case = request_password_reset
    reset_password_use_case = reset_password
