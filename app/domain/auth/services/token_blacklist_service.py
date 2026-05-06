"""Token blacklist service for managing invalidated tokens."""
from __future__ import annotations

import logging
from typing import Optional
from uuid import UUID

from app.core.config import Settings
from app.core.security.token_blacklist import TokenBlacklist
from app.domain.auth.interfaces.token_blacklist_service import ITokenBlacklistService
from app.domain.auth.value_objects import TokenType

logger = logging.getLogger(__name__)

class TokenBlacklistService(ITokenBlacklistService):
    """Service for managing token blacklisting operations."""

    def __init__(
        self,
        token_blacklist: TokenBlacklist,
        settings: Settings,
    ) -> None:
        """Initialize token blacklist service.

        Args:
            token_blacklist: TokenBlacklist instance
            settings: Application settings
        """
        self._token_blacklist = token_blacklist
        self._settings = settings

    async def blacklist_token(
        self,
        jti: str,
        user_id: UUID,
        token_type: TokenType = TokenType.ACCESS,
        expires_in: Optional[int] = None,
        reason: Optional[str] = None,
    ) -> bool:
        """Add a token to the blacklist.

        Args:
            jti: JWT ID
            user_id: User ID
            token_type: Type of token (access/refresh)
            expires_in: Optional TTL in seconds
            reason: Optional reason for blacklisting

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            ttl = expires_in or self._get_default_ttl(token_type)
            logger.info(
                f"Blacklisting token {jti} for user {user_id} "
                f"(type: {token_type.value}, ttl: {ttl}s, reason: {reason or 'not specified'})"
            )
            return await self._token_blacklist.blacklist_token(
                jti=jti,
                ttl=ttl,
            )
        except Exception as e:
            logger.error(f"Failed to blacklist token {jti}: {e}", exc_info=True)
            return False

    async def blacklist_user_tokens(
        self,
        user_id: UUID,
        expires_in: Optional[int] = None,
        reason: Optional[str] = None,
    ) -> bool:
        """Blacklist all tokens for a user.

        Args:
            user_id: User ID
            expires_in: Optional TTL in seconds
            reason: Optional reason for blacklisting

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            ttl = expires_in or self._get_default_ttl()
            logger.info(
                f"Blacklisting all tokens for user {user_id} "
                f"(ttl: {ttl}s, reason: {reason or 'not specified'})"
            )
            return await self._token_blacklist.blacklist_user_tokens(
                user_id=str(user_id),
                ttl=ttl,
            )
        except Exception as e:
            logger.error(f"Failed to blacklist tokens for user {user_id}: {e}", exc_info=True)
            return False

    async def is_blacklisted(self, jti: str) -> bool:
        """Check if a token is blacklisted.

        Args:
            jti: JWT ID

        Returns:
            bool: True if blacklisted, False otherwise
        """
        try:
            is_blacklisted = await self._token_blacklist.is_blacklisted(jti)
            if is_blacklisted:
                logger.debug(f"Token {jti} is blacklisted")
            return is_blacklisted
        except Exception as e:
            logger.error(f"Failed to check token blacklist status for {jti}: {e}", exc_info=True)
            return True  # Fail-safe: treat as blacklisted on error

    async def get_user_min_iat(self, user_id: UUID | str) -> int:
        """Get minimum issued-at timestamp for user tokens.

        Args:
            user_id: User ID

        Returns:
            int: Timestamp (seconds) or 0 if not set
        """
        try:
            return await self._token_blacklist.get_user_min_iat(str(user_id))
        except Exception as e:
            logger.error(f"Failed to get min IAT for user {user_id}: {e}", exc_info=True)
            return 0

    def _get_setting(self, *names, default=None):
        """Return the first non-None settings attribute from names (backwards-compatible)."""
        for name in names:
            val = getattr(self._settings, name, None)
            if val is not None:
                return val
        return default

    def _get_default_ttl(self, token_type: TokenType = TokenType.ACCESS) -> int:
        """Get default TTL in seconds based on token type.

        Uses application JWT settings to derive TTL to avoid ambiguity between
        different historical setting names. Non-breaking: tries multiple names.
        """
        try:
            if token_type == TokenType.REFRESH:
                # Try multiple possible settings names (days → seconds)
                refresh_days = self._get_setting("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "REFRESH_TOKEN_EXPIRE_DAYS")
                if refresh_days is not None:
                    return int(refresh_days) * 24 * 3600
                refresh_seconds = self._get_setting("JWT_REFRESH_TOKEN_EXPIRE_SECONDS", "REFRESH_TOKEN_EXPIRE_SECONDS")
                if refresh_seconds is not None:
                    return int(refresh_seconds)
                # Last resort default (30 days)
                return 30 * 24 * 3600
            else:
                access_seconds = self._get_setting("JWT_ACCESS_TOKEN_EXPIRE_SECONDS", "ACCESS_TOKEN_EXPIRE_SECONDS")
                if access_seconds is not None:
                    return int(access_seconds)
                access_minutes = self._get_setting("ACCESS_TOKEN_EXPIRE_MINUTES", "JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
                if access_minutes is not None:
                    return int(access_minutes) * 60
                # Last resort default (15 minutes)
                return 15 * 60
        except Exception:
            # Fail-safe default
            return 15 * 60

    async def get_blacklist_stats(self) -> dict:
        """Get statistics about the token blacklist.

        Returns:
            dict: Statistics including total blacklisted tokens, user-level blocks, etc.
        """
        try:
            stats = await self._token_blacklist.get_stats()
            logger.debug(f"Blacklist stats: {stats}")
            return stats
        except Exception as e:
            logger.error(f"Failed to get blacklist stats: {e}", exc_info=True)
            return {
                "error": str(e),
                "total_blacklisted": 0,
                "user_level_blocks": 0,
            }

    async def cleanup_expired_tokens(self) -> int:
        """Clean up expired tokens from the blacklist.

        Returns:
            int: Number of tokens cleaned up
        """
        try:
            count = await self._token_blacklist.cleanup_expired()
            logger.info(f"Cleaned up {count} expired tokens from blacklist")
            return count
        except Exception as e:
            logger.error(f"Failed to cleanup expired tokens: {e}", exc_info=True)
            return 0

    async def is_user_tokens_blacklisted(self, user_id: UUID | str) -> bool:
        """Check if all tokens for a user are blacklisted.

        Args:
            user_id: User ID

        Returns:
            bool: True if user has active blacklist, False otherwise
        """
        try:
            min_iat = await self.get_user_min_iat(user_id)
            return min_iat > 0
        except Exception as e:
            logger.error(f"Failed to check user blacklist status for {user_id}: {e}", exc_info=True)
            return False

    async def get_blacklisted_tokens_count(self, user_id: Optional[UUID | str] = None) -> int:
        """Get count of blacklisted tokens.

        Args:
            user_id: Optional user ID to filter by specific user

        Returns:
            int: Number of blacklisted tokens
        """
        try:
            if user_id:
                # Check if user has min_iat set (user-level blacklist)
                min_iat = await self.get_user_min_iat(user_id)
                if min_iat > 0:
                    logger.debug(f"User {user_id} has user-level token blacklist")
                    # User-level blacklist means all tokens before min_iat are blacklisted
                    # We can't count individual tokens, so return a sentinel value
                    return -1  # Indicates user-level blacklist is active
                return 0
            else:
                # Get total count from blacklist storage
                count = await self._token_blacklist.get_total_count()
                return count
        except Exception as e:
            logger.error(f"Failed to get blacklisted tokens count: {e}", exc_info=True)
            return 0
