from __future__ import annotations

import logging
from typing import Optional, TYPE_CHECKING, Any

import redis.asyncio as redis

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class TokenBlacklist:
    """Redis-based token blacklist for JWT invalidation.

    Keys:
      - blacklist:jti:{jti} -> value '1' with expiry (TTL in seconds)
      - blacklist:user:{user_id} -> value min_iat (timestamp seconds) with expiry (TTL in seconds)

    TTL units: seconds throughout (explicit).
    """

    def __init__(self, settings: Any, redis_client: Optional[redis.Redis] = None):
        self.settings = settings
        self.redis_client = redis_client
        # prefer explicit setting name; fallback to 3600 seconds
        self.default_ttl = int(getattr(settings, "TOKEN_BLACKLIST_TTL", 3600))

    async def _get_redis(self) -> redis.Redis:
        """Get Redis client."""
        if not self.redis_client:
            logger.error("Redis client not initialized in TokenBlacklist")
            raise RuntimeError("Redis client not initialized")
        return self.redis_client

    async def blacklist_token(self, jti: str, ttl: Optional[int] = None) -> bool:
        """Add token JTI to blacklist."""
        try:
            redis_client = await self._get_redis()
            key = f"blacklist:jti:{jti}"
            expire_time = ttl or self.default_ttl

            await redis_client.setex(key, expire_time, "1")
            logger.info(f"Token {jti} blacklisted for {expire_time}s")
            return True

        except Exception as exc:
            logger.error(f"Failed to blacklist token {jti}: {exc}")
            return False

    async def is_blacklisted(self, jti: str) -> bool:
        """Check if token is blacklisted."""
        try:
            redis_client = await self._get_redis()
            key = f"blacklist:jti:{jti}"
            return bool(await redis_client.exists(key))

        except Exception as exc:
            logger.error(f"Failed to check blacklist for {jti}: {exc}")
            return False

    async def blacklist_user_tokens(
        self, user_id: str, ttl: Optional[int] = None
    ) -> bool:
        """Blacklist all tokens for a user (by setting min IAT)."""
        try:
            redis_client = await self._get_redis()
            key = f"blacklist:user:{user_id}"

            # Use current timestamp as minimum IAT
            import time

            current_ts = int(time.time())

            # If a custom TTL isn't provided, use a reasonable default
            # (e.g., refresh token duration) or the default_ttl
            expire_time = ttl or self.default_ttl

            await redis_client.setex(key, expire_time, str(current_ts))
            logger.info(f"User {user_id} tokens invalidated, min_iat: {current_ts}")
            return True

        except Exception as exc:
            logger.error(f"Failed to blacklist user {user_id} tokens: {exc}")
            return False

    async def get_user_min_iat(self, user_id: str) -> int:
        """Get minimum issued-at timestamp for user tokens."""
        try:
            redis_client = await self._get_redis()
            key = f"blacklist:user:{user_id}"
            min_iat = await redis_client.get(key)
            return int(min_iat) if min_iat else 0

        except Exception as exc:
            logger.error(f"Failed to get min IAT for {user_id}: {exc}")
            return 0
