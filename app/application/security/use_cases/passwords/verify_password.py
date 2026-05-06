"""
Use case for verifying passwords.

This module contains the VerifyPasswordUseCase class which handles secure password
verification against a stored hash.
"""
from dataclasses import dataclass

import opentelemetry.trace as trace
from dependency_injector.wiring import Provide

from app.application.security.interfaces import PasswordService
from app.application.security.use_cases.base import UseCase

tracer = trace.get_tracer(__name__)


@dataclass(frozen=True)
class VerifyPasswordInput:
    """Input data for verifying a password."""

    plain_password: str
    hashed_password: str


@dataclass(frozen=True)
class VerifyPasswordOutput:
    """Output data containing the verification result."""

    is_valid: bool
    needs_update: bool = False


class VerifyPasswordUseCase(UseCase[VerifyPasswordInput, VerifyPasswordOutput]):
    """Use case for verifying passwords against a stored hash.

    This use case handles the secure verification of passwords against a stored
    hash, including checking if the hash needs to be updated to a stronger algorithm.
    """

    def __init__(
        self,
        password_service: PasswordService,
    ) -> None:
        """Initialize the use case with required dependencies.

        Args:
            password_service: Service for password operations
        """
        self._password_service = password_service

    @classmethod
    def create(
        cls,
        password_service: PasswordService = Provide["password_service"],
    ) -> "VerifyPasswordUseCase":
        """Create an instance of the use case using dependency injection.

        Args:
            password_service: Injected password service

        Returns:
            An instance of VerifyPasswordUseCase
        """
        return cls(password_service=password_service)

    async def execute(self, input_data: VerifyPasswordInput) -> VerifyPasswordOutput:
        """Execute the use case to verify a password.

        Args:
            input_data: Input data containing the password and hash to verify

        Returns:
            VerifyPasswordOutput indicating if the password is valid and if the hash needs updating
        """
        result = await self._password_service.verify_password(
            plain_password=input_data.plain_password,
            hashed_password=input_data.hashed_password,
        )

        return VerifyPasswordOutput(
            is_valid=result.is_valid,
            needs_update=result.needs_update,
        )
