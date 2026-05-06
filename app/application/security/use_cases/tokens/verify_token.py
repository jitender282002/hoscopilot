"""
Use case for verifying JWT tokens.

This module contains the VerifyTokenUseCase class which handles the verification
and decoding of JWT tokens, including validation of signatures and expiration.
"""
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import opentelemetry.trace as trace
from dependency_injector.wiring import Provide

from app.application.security.interfaces import JWTService
from app.application.security.use_cases.base import UseCase

tracer = trace.get_tracer(__name__)


@dataclass(frozen=True)
class VerifyTokenInput:
    """Input data for verifying a token."""

    token: str
    token_type: Optional[str] = None
    required_scopes: Optional[List[str]] = None


@dataclass(frozen=True)
class VerifyTokenOutput:
    """Output data containing the decoded token payload."""

    is_valid: bool
    payload: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class VerifyTokenUseCase(UseCase[VerifyTokenInput, VerifyTokenOutput]):
    """Use case for verifying JWT tokens.

    This use case handles the verification of JWT tokens, including signature
    validation, expiration checks, and optional scope validation.
    """

    def __init__(
        self,
        jwt_service: JWTService,
    ) -> None:
        """Initialize the use case with required dependencies.

        Args:
            jwt_service: Service for JWT operations
        """
        self._jwt_service = jwt_service

    @classmethod
    def create(
        cls,
        jwt_service: JWTService = Provide["jwt_service"],
    ) -> "VerifyTokenUseCase":
        """Create an instance of the use case using dependency injection.

        Args:
            jwt_service: Injected JWT service

        Returns:
            An instance of VerifyTokenUseCase
        """
        return cls(jwt_service=jwt_service)

    async def execute(self, input_data: VerifyTokenInput) -> VerifyTokenOutput:
        """Execute the use case to verify a token.

        Args:
            input_data: Input data containing the token to verify

        Returns:
            VerifyTokenOutput indicating if the token is valid and containing the decoded payload
        """
        try:
            # Verify the token signature and decode it
            payload = await self._jwt_service.decode_token(input_data.token)

            # Check token type if specified
            if input_data.token_type and payload.get("type") != input_data.token_type:
                return VerifyTokenOutput(
                    is_valid=False,
                    error=f"Invalid token type. Expected {input_data.token_type}",
                )

            # Check required scopes if specified
            if input_data.required_scopes:
                token_scopes = payload.get("scopes", [])
                if not all(
                    scope in token_scopes for scope in input_data.required_scopes
                ):
                    return VerifyTokenOutput(
                        is_valid=False,
                        error="Insufficient permissions",
                    )

            return VerifyTokenOutput(
                is_valid=True,
                payload=payload,
            )

        except Exception as e:
            return VerifyTokenOutput(
                is_valid=False,
                error=str(e),
            )
