"""
Security service providing unified interface for security operations.

This module contains the SecurityService class which acts as a facade for all
security-related operations, providing a clean and simple API for the rest
of the application.
"""
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from app.application.security.use_cases.auth import (
    AuthenticateUserUseCase,
    AuthenticateUserInput,
    AuthenticateUserOutput,
)
from app.application.security.use_cases.keys import (
    RotateRSAKeysUseCase,
    RotateRSAKeysInput,
    RotateRSAKeysOutput,
)
from app.application.security.use_cases.passwords import (
    HashPasswordUseCase,
    HashPasswordInput,
    HashPasswordOutput,
    VerifyPasswordUseCase,
    VerifyPasswordInput,
    VerifyPasswordOutput,
)
from app.application.security.use_cases.tokens import (
    CreateAccessTokenUseCase,
    CreateAccessTokenInput,
    CreateAccessTokenOutput,
    CreateRefreshTokenUseCase,
    CreateRefreshTokenInput,
    CreateRefreshTokenOutput,
    VerifyTokenUseCase,
    VerifyTokenInput,
    VerifyTokenOutput,
)


class SecurityService:
    """Unified security service providing a facade for all security operations.

    This service acts as a facade that simplifies access to all security-related
    use cases, providing a clean and consistent API for the rest of the application.
    """

    def __init__(
        self,
        create_access_token: CreateAccessTokenUseCase,
        create_refresh_token: CreateRefreshTokenUseCase,
        verify_token: VerifyTokenUseCase,
        hash_password: HashPasswordUseCase,
        verify_password: VerifyPasswordUseCase,
        authenticate_user: AuthenticateUserUseCase,
        rotate_rsa_keys: RotateRSAKeysUseCase,
        logger: logging.Logger,
    ) -> None:
        """Initialize the security service with all required use cases.

        Args:
            create_access_token: Use case for creating access tokens
            create_refresh_token: Use case for creating refresh tokens
            verify_token: Use case for verifying tokens
            hash_password: Use case for hashing passwords
            verify_password: Use case for verifying passwords
            authenticate_user: Use case for user authentication
            rotate_rsa_keys: Use case for rotating RSA keys
            logger: Logger for security operations
        """
        self._create_access_token = create_access_token
        self._create_refresh_token = create_refresh_token
        self._verify_token = verify_token
        self._hash_password = hash_password
        self._verify_password = verify_password
        self._authenticate_user = authenticate_user
        self._rotate_rsa_keys = rotate_rsa_keys
        self._logger = logger

    # Token Management Methods

    async def create_access_token(
        self,
        subject: str,
        scopes: Optional[List[str]] = None,
        expires_delta: Optional[timedelta] = None,
        **custom_claims: Any,
    ) -> CreateAccessTokenOutput:
        """Create a new access token.

        Args:
            subject: The subject (usually user ID or email)
            scopes: List of scopes/permissions for the token
            expires_delta: Custom expiration time
            **custom_claims: Additional claims to include

        Returns:
            CreateAccessTokenOutput containing the access token
        """
        input_data = CreateAccessTokenInput(
            subject=subject,
            scopes=scopes,
            expires_delta=expires_delta,
            custom_claims=custom_claims,
        )
        return await self._create_access_token.execute(input_data)

    async def create_refresh_token(
        self,
        subject: str,
        jti: str,
        expires_delta: Optional[timedelta] = None,
        **custom_claims: Any,
    ) -> CreateRefreshTokenOutput:
        """Create a new refresh token.

        Args:
            subject: The subject (usually user ID or email)
            jti: JWT ID for the refresh token
            expires_delta: Custom expiration time
            **custom_claims: Additional claims to include

        Returns:
            CreateRefreshTokenOutput containing the refresh token
        """
        input_data = CreateRefreshTokenInput(
            subject=subject,
            jti=jti,
            expires_delta=expires_delta,
            custom_claims=custom_claims,
        )
        return await self._create_refresh_token.execute(input_data)

    async def verify_token(
        self,
        token: str,
        token_type: Optional[str] = None,
        required_scopes: Optional[List[str]] = None,
    ) -> VerifyTokenOutput:
        """Verify a JWT token.

        Args:
            token: The JWT token to verify
            token_type: Expected token type (e.g., 'access', 'refresh')
            required_scopes: Required scopes/permissions

        Returns:
            VerifyTokenOutput with verification result and payload
        """
        input_data = VerifyTokenInput(
            token=token,
            token_type=token_type,
            required_scopes=required_scopes,
        )
        return await self._verify_token.execute(input_data)

    # Password Management Methods

    async def hash_password(self, password: str) -> HashPasswordOutput:
        """Hash a password securely.

        Args:
            password: The plain text password to hash

        Returns:
            HashPasswordOutput containing the hashed password
        """
        input_data = HashPasswordInput(password=password)
        return await self._hash_password.execute(input_data)

    async def verify_password(
        self, plain_password: str, hashed_password: str
    ) -> VerifyPasswordOutput:
        """Verify a password against a hash.

        Args:
            plain_password: The plain text password to verify
            hashed_password: The hashed password to verify against

        Returns:
            VerifyPasswordOutput with verification result
        """
        input_data = VerifyPasswordInput(
            plain_password=plain_password,
            hashed_password=hashed_password,
        )
        return await self._verify_password.execute(input_data)

    # Authentication Methods

    async def authenticate_user(
        self,
        username: str,
        password: str,
        request_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuthenticateUserOutput:
        """Authenticate a user with credentials.

        Args:
            username: The username or email
            password: The plain text password
            request_ip: The IP address of the request
            user_agent: The user agent string

        Returns:
            AuthenticateUserOutput with authentication result and tokens

        Raises:
            AuthenticationError: If authentication fails
        """
        input_data = AuthenticateUserInput(
            username=username,
            password=password,
            request_ip=request_ip,
            user_agent=user_agent,
        )
        return await self._authenticate_user.execute(input_data)

    # Key Management Methods

    async def rotate_rsa_keys(
        self, force_rotation: bool = False, key_size: Optional[int] = None
    ) -> RotateRSAKeysOutput:
        """Rotate RSA keys for JWT signing.

        Args:
            force_rotation: Force rotation even if not needed
            key_size: Custom key size for the new keys

        Returns:
            RotateRSAKeysOutput with rotation results
        """
        input_data = RotateRSAKeysInput(
            force_rotation=force_rotation,
            key_size=key_size,
        )
        return await self._rotate_rsa_keys.execute(input_data)

    # Utility Methods

    def get_logger(self) -> logging.Logger:
        """Get the security logger.

        Returns:
            The logger instance for security operations
        """
        return self._logger

    async def health_check(self) -> Dict[str, Any]:
        """Perform a health check on security services.

        Returns:
            Dict containing health status of security components
        """
        health_status = {
            "security_service": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "components": {
                "token_services": "healthy",
                "password_services": "healthy",
                "auth_services": "healthy",
                "key_services": "healthy",
            },
        }

        # Add more detailed health checks as needed
        try:
            # Test password hashing
            test_result = await self.hash_password("test_password")
            if test_result.hashed_password:
                health_status["components"]["password_services"] = "healthy"
            else:
                health_status["components"]["password_services"] = "unhealthy"
        except Exception as e:
            health_status["components"]["password_services"] = f"error: {str(e)}"

        return health_status
