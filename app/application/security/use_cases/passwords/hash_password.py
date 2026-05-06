"""
Use case for hashing passwords.

This module contains the HashPasswordUseCase class which handles secure password
hashing using a strong cryptographic hash function.
"""
from dataclasses import dataclass

import opentelemetry.trace as trace
from dependency_injector.wiring import Provide

from app.application.security.interfaces import PasswordService
from app.application.security.use_cases.base import UseCase

tracer = trace.get_tracer(__name__)


@dataclass(frozen=True)
class HashPasswordInput:
    """Input data for hashing a password."""

    password: str


@dataclass(frozen=True)
class HashPasswordOutput:
    """Output data containing the hashed password."""

    hashed_password: str


class HashPasswordUseCase(UseCase[HashPasswordInput, HashPasswordOutput]):
    """Use case for securely hashing passwords.

    This use case handles the secure hashing of passwords using a strong
    cryptographic hash function (typically bcrypt with an appropriate work factor).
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
    ) -> "HashPasswordUseCase":
        """Create an instance of the use case using dependency injection.

        Args:
            password_service: Injected password service

        Returns:
            An instance of HashPasswordUseCase
        """
        return cls(password_service=password_service)

    async def execute(self, input_data: HashPasswordInput) -> HashPasswordOutput:
        """Execute the use case to hash a password.

        Args:
            input_data: Input data containing the password to hash

        Returns:
            HashPasswordOutput containing the hashed password
        """
        with tracer.start_as_current_span("security.hash_password") as span:
            span.set_attribute("operation", "hash_password")
            try:
                hashed_password = await self._password_service.hash_password(
                    input_data.password
                )
                span.set_status(trace.Status(trace.StatusCode.OK))
                return HashPasswordOutput(hashed_password=hashed_password)
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                raise
