"""Interfaces for token service."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Union
from uuid import UUID

from app.domain.auth.value_objects import TokenType


class ITokenService(ABC):
    """Interface for token service."""

    @abstractmethod
    async def create_token(
        self,
        subject: Dict[str, Any],
        token_type: TokenType = TokenType.ACCESS,
        expires_delta: Optional[timedelta] = None,
        **extra_claims: Any,
    ) -> str:
        """Create a new JWT token.

        Args:
            subject: Subject to include in the token
            token_type: Type of token to create
            expires_delta: Optional expiration time delta
            **extra_claims: Additional claims to include

        Returns:
            str: Encoded JWT token
        """
        raise NotImplementedError

    @abstractmethod
    async def verify_token(
        self,
        token: str,
        token_type: Optional[TokenType] = None,
    ) -> Dict[str, Any]:
        """Verify a JWT token.

        Args:
            token: Token to verify
            token_type: Expected token type

        Returns:
            Dict[str, Any]: Decoded token payload

        Raises:
            InvalidTokenError: If the token is invalid
            TokenExpiredError: If the token has expired
            TokenRevokedError: If the token has been revoked
        """
        raise NotImplementedError

    @abstractmethod
    async def revoke_token(
        self,
        token: str,
        reason: Optional[str] = None,
    ) -> bool:
        """Revoke a token.

        Args:
            token: Token to revoke
            reason: Optional reason for revocation

        Returns:
            bool: True if successful, False otherwise
        """
        raise NotImplementedError

    @abstractmethod
    async def revoke_all_tokens(
        self,
        user_id: Union[UUID, str],
        reason: Optional[str] = None,
    ) -> bool:
        """Revoke all tokens for a user.

        Args:
            user_id: User ID
            reason: Optional reason for revocation

        Returns:
            bool: True if successful, False otherwise
        """
        raise NotImplementedError

    @abstractmethod
    def get_token_expiration(
        self,
        token: str,
    ) -> Optional[datetime]:
        """Get the expiration time of a token.

        Args:
            token: Token to check

        Returns:
            Optional[datetime]: Expiration time, or None if invalid
        """
        raise NotImplementedError

    @abstractmethod
    async def refresh_access_token(
        self,
        refresh_token: str,
        rotate_refresh_token: bool = True,
    ) -> Dict[str, str]:
        """Refresh an access token using a refresh token.

        Args:
            refresh_token: Valid refresh token
            rotate_refresh_token: Whether to rotate the refresh token (recommended)

        Returns:
            Dict[str, str]: New tokens (access_token, refresh_token if rotated)

        Raises:
            InvalidTokenError: If the refresh token is invalid
            TokenExpiredError: If the refresh token has expired
            TokenRevokedError: If the refresh token has been revoked
        """
        raise NotImplementedError

    @abstractmethod
    async def introspect_token(
        self,
        token: str,
    ) -> Dict[str, Any]:
        """Introspect a token to get its metadata without full verification.

        Args:
            token: Token to introspect

        Returns:
            Dict[str, Any]: Token metadata including active status, claims, etc.
        """
        raise NotImplementedError

    @abstractmethod
    async def verify_tokens_batch(
        self,
        tokens: list[str],
        token_type: Optional[TokenType] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """Verify multiple tokens in batch.

        Args:
            tokens: List of tokens to verify
            token_type: Expected token type

        Returns:
            Dict[str, Dict[str, Any]]: Map of token to payload or error info
        """
        raise NotImplementedError

    @abstractmethod
    async def get_active_tokens_count(
        self,
        user_id: Union[UUID, str],
    ) -> int:
        """Get count of active (non-revoked) tokens for a user.

        Args:
            user_id: User ID

        Returns:
            int: Number of active tokens
        """
        raise NotImplementedError

    @abstractmethod
    async def validate_token_claims(
        self,
        token: str,
        required_claims: Dict[str, Any],
    ) -> bool:
        """Validate that a token contains specific claims with expected values.

        Args:
            token: Token to validate
            required_claims: Dictionary of claim names and expected values

        Returns:
            bool: True if all claims match, False otherwise
        """
        raise NotImplementedError
