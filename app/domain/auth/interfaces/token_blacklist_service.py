"""Interfaces for token blacklist service."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional
from uuid import UUID

from app.domain.auth.value_objects import TokenType


class ITokenBlacklistService(ABC):
    """Interface for token blacklist service."""

    @abstractmethod
    async def blacklist_token(
        self,
        jti: str,
        user_id: UUID,
        token_type: TokenType = TokenType.ACCESS,
        expires_in: Optional[int] = None,
    ) -> bool:
        """Add a token to the blacklist.

        Args:
            jti: JWT ID
            user_id: User ID
            token_type: Type of token (access/refresh)
            expires_in: Optional TTL in seconds

        Returns:
            bool: True if successful, False otherwise
        """
        raise NotImplementedError

    @abstractmethod
    async def blacklist_user_tokens(
        self,
        user_id: UUID,
        expires_in: Optional[int] = None,
    ) -> bool:
        """Blacklist all tokens for a user.

        Args:
            user_id: User ID
            expires_in: Optional TTL in seconds

        Returns:
            bool: True if successful, False otherwise
        """
        raise NotImplementedError

    @abstractmethod
    async def is_blacklisted(self, jti: str) -> bool:
        """Check if a token is blacklisted.

        Args:
            jti: JWT ID

        Returns:
            bool: True if blacklisted, False otherwise
        """
        raise NotImplementedError

    @abstractmethod
    async def get_user_min_iat(self, user_id: UUID | str) -> int:
        """Get minimum issued-at timestamp for user tokens.

        Args:
            user_id: User ID

        Returns:
            int: Timestamp (seconds) or 0 if not set
        """
        raise NotImplementedError

    @abstractmethod
    async def get_blacklist_stats(self) -> dict:
        """Get statistics about the token blacklist.

        Returns:
            dict: Statistics including total blacklisted tokens, user-level blocks, etc.
        """
        raise NotImplementedError

    @abstractmethod
    async def cleanup_expired_tokens(self) -> int:
        """Clean up expired tokens from the blacklist.

        Returns:
            int: Number of tokens cleaned up
        """
        raise NotImplementedError

    @abstractmethod
    async def is_user_tokens_blacklisted(self, user_id: UUID | str) -> bool:
        """Check if all tokens for a user are blacklisted.

        Args:
            user_id: User ID

        Returns:
            bool: True if user has active blacklist, False otherwise
        """
        raise NotImplementedError

    @abstractmethod
    async def get_blacklisted_tokens_count(self, user_id: Optional[UUID | str] = None) -> int:
        """Get count of blacklisted tokens.

        Args:
            user_id: Optional user ID to filter by specific user

        Returns:
            int: Number of blacklisted tokens
        """
        raise NotImplementedError
