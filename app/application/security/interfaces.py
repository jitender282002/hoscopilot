"""Interfaces (abstract base classes) for security module.

These interfaces define the contracts that concrete implementations must follow,
enabling dependency injection and making the code more testable and maintainable.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from .dto import PasswordVerificationResult


class JWTService(ABC):
    """Interface for JWT token operations."""

    @abstractmethod
    async def create_token(
        self,
        subject: str,
        token_type: str = "access",
        expires_delta_seconds: Optional[int] = None,
        **custom_claims: Any,
    ) -> str:
        """Create a new JWT token.

        Args:
            subject: The subject (usually user ID or email)
            token_type: Type of token (e.g., 'access', 'refresh')
            expires_delta_seconds: Optional expiration time in seconds
            **custom_claims: Additional claims to include in the token

        Returns:
            str: Encoded JWT token
        """
        pass

    @abstractmethod
    async def decode_token(self, token: str) -> Dict[str, Any]:
        """Decode and verify a JWT token.

        Args:
            token: The JWT token to decode

        Returns:
            Dict containing the token payload

        Raises:
            JWTError: If the token is invalid or expired
        """
        pass

    @abstractmethod
    async def verify_token(self, token: str) -> bool:
        """Verify if a token is valid.

        Args:
            token: The JWT token to verify

        Returns:
            bool: True if the token is valid, False otherwise
        """
        pass


class PasswordService(ABC):
    """Interface for password hashing and verification."""

    @abstractmethod
    async def hash_password(self, password: str) -> str:
        """Hash a password.

        Args:
            password: The plain text password to hash

        Returns:
            str: The hashed password
        """
        pass

    @abstractmethod
    async def verify_password(
        self, plain_password: str, hashed_password: str
    ) -> PasswordVerificationResult:
        """Verify a password against a hash.

        Args:
            plain_password: The plain text password to verify
            hashed_password: The hashed password to verify against

        Returns:
            PasswordVerificationResult indicating if the password is valid
            and if the hash needs to be updated
        """
        pass


class RSAKeyManager(ABC):
    """Interface for RSA key management."""

    @abstractmethod
    async def get_public_key(self, key_id: Optional[str] = None) -> str:
        """Get a public key for JWT verification.

        Args:
            key_id: Optional key ID to retrieve a specific key

        Returns:
            str: The public key in PEM format
        """
        pass

    @abstractmethod
    async def get_private_key(self) -> str:
        """Get the current private key for JWT signing.

        Returns:
            str: The private key in PEM format
        """
        pass

    @abstractmethod
    async def rotate_keys(self) -> None:
        """Rotate the RSA key pair."""
        pass


class JWKSRegistry(ABC):
    """Interface for JSON Web Key Set (JWKS) management."""

    @abstractmethod
    async def get_jwks(self) -> Dict[str, Any]:
        """Get the current JWKS document.

        Returns:
            Dict containing the JWKS document
        """
        pass

    @abstractmethod
    async def add_key(self, key_data: Dict[str, Any]) -> None:
        """Add a new key to the registry.

        Args:
            key_data: The key data to add
        """
        pass


class ISecurityLogRepository(ABC):
    """Interface for security log repository."""

    @abstractmethod
    async def create(self, event: Any) -> Any:
        """Create a new security log entry."""
        pass

    @abstractmethod
    async def get_recent_login_attempts(
        self, username: str, time_window: Any
    ) -> list[Any]:
        """Get recent login attempts for a username."""
        pass

    @abstractmethod
    async def get_recent_ip_attempts(
        self, ip_address: str, time_window: Any
    ) -> list[Any]:
        """Get recent attempts from an IP address."""
        pass
