"""Redis-based rate limiting implementation.

This module provides a Redis-based implementation of the RateLimiterInterface.
"""
import time
from typing import Tuple

from app.core.security.interfaces.rate_limiter import RateLimiterInterface


class RedisRateLimiter(RateLimiterInterface):
    """Redis-based rate limiting implementation using sorted sets.

    This implementation uses Redis sorted sets to track request counts within time windows
    and provides blocking functionality for rate-limited requests.
    """

    def __init__(self, redis_client, prefix: str = "rate_limit"):
        """Initialize Redis-based rate limiter.

        Args:
            redis_client: Async Redis client instance that implements the required
                Redis commands (zadd, zcount, get, setex, delete, expire)
            prefix: Prefix for Redis keys to prevent key collisions

        Raises:
            ValueError: If redis_client is None
        """
        if redis_client is None:
            raise ValueError("redis_client cannot be None")

        self.redis = redis_client
        self.prefix = prefix or "rate_limit"

    async def is_rate_limited(
        self,
        key: str,
        limit: int,
        window: int = 60,
        block_time: int = 300
    ) -> Tuple[bool, int]:
        """Check if the request should be rate limited.

        Args:
            key: The rate limit key (e.g., "login:127.0.0.1")
            limit: Maximum number of requests allowed in the time window
            window: Time window in seconds (default: 60)
            block_time: Time in seconds to block after exceeding the limit (default: 300)

        Returns:
            Tuple[bool, int]:
                - First element is True if rate limited, False otherwise
                - Second element is number of seconds until the limit resets or block expires

        Raises:
            ValueError: If key is empty or limit is not positive
        """
        if not key:
            raise ValueError("Rate limit key cannot be empty")

        if limit <= 0:
            raise ValueError("Rate limit must be a positive integer")

        try:
            current = int(time.time())
            window_start = current - window
            block_key = f"{self.prefix}:block:{key}"

            # Check if blocked from previous violations
            blocked_until = await self.redis.get(block_key)
            if blocked_until and int(blocked_until) > current:
                return True, int(blocked_until) - current

            # Get request count in current window
            count_key = f"{self.prefix}:count:{key}"
            request_count = await self.redis.zcount(count_key, window_start, current)

            if request_count >= limit:
                # Block the key for the specified block time
                await self.redis.setex(block_key, block_time, current + block_time)
                await self.redis.delete(count_key)  # Clean up the count key
                return True, block_time

            # Add current timestamp to sorted set and extend TTL
            await self.redis.zadd(count_key, {str(current): current})
            await self.redis.expire(count_key, window)
            return False, 0

        except Exception as e:
            # Log the error but don't block requests if there's a Redis issue
            # This is a safety measure to avoid blocking all traffic if Redis is down
            # In production, you might want to use a circuit breaker pattern here
            import logging
            logging.error(f"Rate limiter error: {str(e)}")
            return False, 0
