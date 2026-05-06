"""
Use case for creating refresh tokens.

This module contains the CreateRefreshTokenUseCase class which handles the creation
of JWT refresh tokens that can be used to obtain new access tokens.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

import opentelemetry.trace as trace
from dependency_injector.wiring import Provide

from app.application.security.interfaces import JWTService
from app.application.security.use_cases.base import UseCase
from app.core.config import Settings

tracer = trace.get_tracer(__name__)


@dataclass(frozen=True)
class CreateRefreshTokenInput:
    """Input data for creating a refresh token."""

    subject: str
    jti: str
    expires_delta: Optional[timedelta] = None
    custom_claims: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class CreateRefreshTokenOutput:
    """Output data containing the created refresh token."""

    refresh_token: str
    expires_at: datetime


class CreateRefreshTokenUseCase(
    UseCase[CreateRefreshTokenInput, CreateRefreshTokenOutput]
):
    """Use case for creating JWT refresh tokens.

    This use case handles the creation of long-lived refresh tokens that can be used
    to obtain new access tokens without requiring re-authentication.
    """

    def __init__(
        self,
        jwt_service: JWTService,
        settings: Settings,
    ) -> None:
        """Initialize the use case with required dependencies.

        Args:
            jwt_service: Service for JWT operations
            settings: Application settings
        """
        self._jwt_service = jwt_service
        self._settings = settings

    @classmethod
    def create(
        cls,
        jwt_service: JWTService = Provide["jwt_service"],
        settings: Settings = Provide["settings"],
    ) -> "CreateRefreshTokenUseCase":
        """Create an instance of the use case using dependency injection.

        Args:
            jwt_service: Injected JWT service
            settings: Injected application settings

        Returns:
            An instance of CreateRefreshTokenUseCase
        """
        return cls(jwt_service=jwt_service, settings=settings)

    async def execute(
        self, input_data: CreateRefreshTokenInput
    ) -> CreateRefreshTokenOutput:
        """Execute the use case to create a refresh token.

        Args:
            input_data: Input data for token creation

        Returns:
            CreateRefreshTokenOutput containing the refresh token and expiration time

        Raises:
            Exception: If token creation fails
        """
        expires_delta = input_data.expires_delta or timedelta(
            days=getattr(self._settings, "REFRESH_TOKEN_EXPIRE_DAYS", 7)
        )

        # Prepare token data
        token_data = {
            "sub": input_data.subject,
            "jti": input_data.jti,
            "type": "refresh",
        }
        # Add custom claims if provided
        if input_data.custom_claims:
            token_data.update(input_data.custom_claims)

        # Create the token
        refresh_token = await self._jwt_service.create_token(
            subject=input_data.subject,
            token_type="refresh",
            expires_delta_seconds=int(expires_delta.total_seconds()),
            **token_data,
        )

        expires_at = datetime.now(timezone.utc) + expires_delta

        return CreateRefreshTokenOutput(
            refresh_token=refresh_token,
            expires_at=expires_at,
        )
