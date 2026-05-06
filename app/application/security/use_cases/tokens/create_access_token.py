"""
Use case for creating access tokens.

This module contains the CreateAccessTokenUseCase class which handles the creation
of JWT access tokens with appropriate claims and expiration.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import opentelemetry.trace as trace
from dependency_injector.wiring import Provide

from app.application.security.interfaces import JWTService
from app.application.security.use_cases.base import UseCase
from app.core.config import Settings

tracer = trace.get_tracer(__name__)


@dataclass(frozen=True)
class CreateAccessTokenInput:
    """Input data for creating an access token."""

    subject: str
    scopes: List[str] = None
    expires_delta: Optional[timedelta] = None
    custom_claims: Optional[Dict[str, Any]] = None

    def __post_init__(self):
        if self.scopes is None:
            object.__setattr__(self, "scopes", [])


@dataclass(frozen=True)
class CreateAccessTokenOutput:
    """Output data containing the created access token."""

    access_token: str
    expires_at: datetime


class CreateAccessTokenUseCase(
    UseCase[CreateAccessTokenInput, CreateAccessTokenOutput]
):
    """Use case for creating JWT access tokens.

    This use case handles the creation of short-lived access tokens with the
    appropriate claims and expiration time.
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
    ) -> "CreateAccessTokenUseCase":
        """Create an instance of the use case using dependency injection.

        Args:
            jwt_service: Injected JWT service
            settings: Injected application settings

        Returns:
            An instance of CreateAccessTokenUseCase
        """
        return cls(jwt_service=jwt_service, settings=settings)

    async def execute(
        self, input_data: CreateAccessTokenInput
    ) -> CreateAccessTokenOutput:
        """Execute the use case to create an access token.

        Args:
            input_data: Input data for token creation

        Returns:
            CreateAccessTokenOutput containing the access token and expiration time

        Raises:
            Exception: If token creation fails
        """
        expires_delta = input_data.expires_delta or timedelta(
            minutes=getattr(self._settings, "ACCESS_TOKEN_EXPIRE_MINUTES", 15)
        )

        # Prepare token data
        token_data = {
            "sub": input_data.subject,
            "scopes": input_data.scopes,
            "type": "access",
        }

        # Add custom claims if provided
        if input_data.custom_claims:
            token_data.update(input_data.custom_claims)

        # Create the token
        access_token = await self._jwt_service.create_token(
            subject=input_data.subject,
            token_type="access",
            expires_delta_seconds=int(expires_delta.total_seconds()),
            **token_data,
        )

        expires_at = datetime.now(timezone.utc) + expires_delta

        return CreateAccessTokenOutput(
            access_token=access_token,
            expires_at=expires_at,
        )
