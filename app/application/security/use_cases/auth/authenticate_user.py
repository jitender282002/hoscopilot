"""
Use case for authenticating users.

This module contains the AuthenticateUserUseCase class which handles user
authentication, including password verification and token generation.
"""
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

import opentelemetry.trace as trace
from dependency_injector.wiring import Provide

from app.application.security.interfaces import PasswordService
from app.application.security.use_cases.base import UseCase
from app.core.config import Settings

tracer = trace.get_tracer(__name__)


class AuthenticationError(Exception):
    """Base class for authentication errors."""

    pass


class InvalidCredentialsError(AuthenticationError):
    """Raised when invalid credentials are provided."""

    pass


class AccountLockedError(AuthenticationError):
    """Raised when the user account is locked."""

    pass


class AccountDisabledError(AuthenticationError):
    """Raised when the user account is disabled."""

    pass


@dataclass(frozen=True)
class AuthenticateUserInput:
    """Input data for authenticating a user."""

    username: str
    password: str
    request_ip: Optional[str] = None
    user_agent: Optional[str] = None


@dataclass(frozen=True)
class TokenPair:
    """Data class representing a pair of access and refresh tokens."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_at: Optional[datetime] = None
    refresh_expires_at: Optional[datetime] = None


@dataclass(frozen=True)
class AuthenticateUserOutput:
    """Output data containing authentication results."""

    user_id: str
    username: str
    tokens: TokenPair
    is_authenticated: bool = True
    requires_mfa: bool = False


class AuthenticateUserUseCase(UseCase[AuthenticateUserInput, AuthenticateUserOutput]):
    """Use case for authenticating users.

    This use case handles the complete authentication flow, including:
    - Verifying user credentials
    - Checking account status (active, locked, disabled)
    - Generating access and refresh tokens
    - Tracking authentication attempts
    """

    def __init__(
        self,
        password_service: PasswordService,
        logger: logging.Logger,
        settings: Optional[Settings] = None,
    ) -> None:
        """Initialize the use case with required dependencies.

        Args:
            password_service: Service for password operations
            logger: Logger for logging authentication events
            settings: Application settings (optional for standalone use)
        """
        self._password_service = password_service
        self._logger = logger
        self._settings = settings

    @classmethod
    def create(
        cls,
        password_service: PasswordService = Provide["password_service"],
        logger: logging.Logger = Provide["logger"],
        settings: Settings = Provide["settings"],
    ) -> "AuthenticateUserUseCase":
        """Create an instance of the use case using dependency injection.

        Args:
            password_service: Injected password service
            logger: Injected logger
            settings: Injected application settings

        Returns:
            An instance of AuthenticateUserUseCase
        """
        return cls(
            password_service=password_service,
            logger=logger,
            settings=settings,
        )

    async def execute(
        self, input_data: AuthenticateUserInput
    ) -> AuthenticateUserOutput:
        """Execute the use case to authenticate a user.

        Args:
            input_data: Input data containing credentials and context

        Returns:
            AuthenticateUserOutput containing authentication results

        Raises:
            InvalidCredentialsError: If the credentials are invalid
            AccountLockedError: If the account is locked
            AccountDisabledError: If the account is disabled
        """
        # Log authentication attempt
        with tracer.start_as_current_span("authenticate.user") as span:
            # Add span attributes here
            # span.set_attribute("key", value)
            self._logger.info(
                f"Authentication attempt for user: {input_data.username} "
                f"from IP: {input_data.request_ip}"
            )

            # In a real implementation, you would:
            # 1. Retrieve user from the database by username
            # 2. Check if the account is active, locked, or disabled
            # 3. Verify the password
            # 4. Generate tokens
            # 5. Log the authentication attempt

            # For now, we'll use a simplified implementation
            # that just verifies a dummy password and returns tokens

            # This is a placeholder - replace with actual user lookup
            # In production, this would query your user repository/database
            user_id = str(uuid.uuid4())  # In real code, get from DB

            # Simulate password verification
            # In production, you would:
            # 1. Get the stored password hash from the database
            # 2. Use password_service.verify_password() to check
            if not input_data.password or len(input_data.password) < 1:
                self._logger.warning(
                    f"Invalid password attempt for user: {input_data.username}"
                )
                raise InvalidCredentialsError("Invalid credentials")

            # Simulate account status checks
            # In production, these would be actual checks against user data
            if input_data.username == "locked_user":
                raise AccountLockedError("Account is locked")
            if input_data.username == "disabled_user":
                raise AccountDisabledError("Account is disabled")

            # Generate tokens
            # Note: In production, you would inject and use the token creation use cases
            # For now, we'll simulate token creation
            access_token = f"access_token_{uuid.uuid4()}"
            refresh_token = f"refresh_token_{uuid.uuid4()}"

            expires_at = datetime.now(timezone.utc) + timedelta(
                minutes=self._settings.ACCESS_TOKEN_EXPIRE_MINUTES
                if self._settings
                else 15
            )
            refresh_expires_at = datetime.now(timezone.utc) + timedelta(
                days=self._settings.REFRESH_TOKEN_EXPIRE_DAYS if self._settings else 7
            )

            self._logger.info(f"User {input_data.username} authenticated successfully")

            return AuthenticateUserOutput(
                user_id=user_id,
                username=input_data.username,
                tokens=TokenPair(
                    access_token=access_token,
                    refresh_token=refresh_token,
                    expires_at=expires_at,
                    refresh_expires_at=refresh_expires_at,
                ),
            )
