"""
Security module for handling authentication, authorization, and cryptographic operations.

This module follows Clean Architecture and Domain-Driven Design principles,
providing a clear separation between domain logic, application services,
and infrastructure concerns.
"""

# Import and re-export all major components for convenience
from .dto import TokenPayload, TokenPair, PasswordVerificationResult
from .interfaces import JWTService, PasswordService, RSAKeyManager, JWKSRegistry
from .services import SecurityService
from .use_cases import (
    UseCase,
    UseCaseWithoutInput,
    CreateAccessTokenUseCase,
    CreateRefreshTokenUseCase,
    VerifyTokenUseCase,
    HashPasswordUseCase,
    VerifyPasswordUseCase,
    AuthenticateUserUseCase,
    RotateRSAKeysUseCase,
)
from .use_cases.auth import (
    AuthenticateUserInput,
    AuthenticateUserOutput,
    AuthenticationError,
    InvalidCredentialsError,
    AccountLockedError,
    AccountDisabledError,
)
from .use_cases.keys import (
    RotateRSAKeysInput,
    RotateRSAKeysOutput,
)
from .use_cases.passwords import (
    HashPasswordInput,
    HashPasswordOutput,
    VerifyPasswordInput,
    VerifyPasswordOutput,
)
from .use_cases.tokens import (
    CreateAccessTokenInput,
    CreateAccessTokenOutput,
    CreateRefreshTokenInput,
    CreateRefreshTokenOutput,
    VerifyTokenInput,
    VerifyTokenOutput,
)

__all__ = [
    # Services
    "SecurityService",
    # Interfaces
    "JWTService",
    "PasswordService",
    "RSAKeyManager",
    "JWKSRegistry",
    # Base Classes
    "UseCase",
    "UseCaseWithoutInput",
    # Use Cases
    "CreateAccessTokenUseCase",
    "CreateRefreshTokenUseCase",
    "VerifyTokenUseCase",
    "HashPasswordUseCase",
    "VerifyPasswordUseCase",
    "AuthenticateUserUseCase",
    "RotateRSAKeysUseCase",
    # DTOs
    "TokenPair",
    "TokenPayload",
    "PasswordVerificationResult",
    # Auth DTOs
    "AuthenticateUserInput",
    "AuthenticateUserOutput",
    "AuthenticationError",
    "InvalidCredentialsError",
    "AccountLockedError",
    "AccountDisabledError",
    # Token DTOs
    "CreateAccessTokenInput",
    "CreateAccessTokenOutput",
    "CreateRefreshTokenInput",
    "CreateRefreshTokenOutput",
    "VerifyTokenInput",
    "VerifyTokenOutput",
    # Password DTOs
    "HashPasswordInput",
    "HashPasswordOutput",
    "VerifyPasswordInput",
    "VerifyPasswordOutput",
    # Key DTOs
    "RotateRSAKeysInput",
    "RotateRSAKeysOutput",
]
