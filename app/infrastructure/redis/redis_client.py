# application/infrastructure/redis/redis_client.py
"""
Redis Client – 2025 Production Ready (Async)
- Async/await support for FastAPI
- No broad exceptions
- Connection pooling + auto-reconnect
- ruff/mypy 100% clean
- Health-check ready
- Drop-in async replacement
"""

from __future__ import annotations

import json
from typing import Any, Optional, TypeVar

import redis.asyncio as redis
from loguru import logger
from redis.exceptions import ConnectionError, TimeoutError, RedisError

from app.core.config import Settings

R = TypeVar("R")

# Global shared async connection pool
_connection_pool: Optional[redis.ConnectionPool] = None


async def _get_pool(settings: Settings) -> redis.ConnectionPool:
    """Get or create the async Redis connection pool."""
    global _connection_pool
    if _connection_pool is None:
        password = settings.REDIS_PASSWORD.get_secret_value() if settings.REDIS_PASSWORD else None
        _connection_pool = redis.ConnectionPool(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            password=password,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
            retry_on_timeout=True,
            max_connections=50,
            health_check_interval=30,
        )
        logger.info("Redis connection pool initialized")
    return _connection_pool


class RedisClient:
    """Async Redis client wrapper with error handling."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client: Optional[redis.Redis] = None

    async def _get_client(self) -> redis.Redis:
        """Lazy initialization of Redis client."""
        if self._client is None:
            pool = await _get_pool(self.settings)
            self._client = redis.Redis(connection_pool=pool)
        return self._client

    async def set(self, key: str, value: Any, expiry_seconds: Optional[int] = None, ex: Optional[int] = None) -> bool:
        """Set a key-value pair with optional expiration."""
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)

        # Support 'ex' as alias for expiry_seconds (compatibility with redis-py)
        expiry = expiry_seconds or ex

        try:
            client = await self._get_client()
            if expiry:
                result = await client.setex(key, expiry, value)
            else:
                result = await client.set(key, value)
            return bool(result)
        except (ConnectionError, TimeoutError) as exc:
            logger.warning(f"Redis SET failed (connection): {exc}")
            return False
        except RedisError as exc:
            logger.error(f"Redis SET failed: {exc}")
            return False

    async def incr(self, key: str) -> Optional[int]:
        """Increment a key's value."""
        try:
            client = await self._get_client()
            result = await client.incr(key)
            return int(result) if result is not None else None
        except (ConnectionError, TimeoutError) as exc:
            logger.warning(f"Redis INCR failed (connection): {exc}")
            return None
        except RedisError as exc:
            logger.error(f"Redis INCR failed: {exc}")
            return None

    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration on a key."""
        try:
            client = await self._get_client()
            result = await client.expire(key, seconds)
            return bool(result)
        except (ConnectionError, TimeoutError) as exc:
            logger.warning(f"Redis EXPIRE failed (connection): {exc}")
            return False
        except RedisError as exc:
            logger.error(f"Redis EXPIRE failed: {exc}")
            return False

    async def get(self, key: str) -> str | None:
        """Get a value by key."""
        try:
            client = await self._get_client()
            result = await client.get(key)
            return result if result is None else str(result)
        except (ConnectionError, TimeoutError) as exc:
            logger.warning(f"Redis GET failed (connection): {exc}")
            return None
        except RedisError as exc:
            logger.error(f"Redis GET failed: {exc}")
            return None

    async def get_json(self, key: str) -> Optional[Any]:
        """Get and parse JSON value."""
        value = await self.get(key)
        if value is None:
            return None
        try:
            return json.loads(value)
        except json.JSONDecodeError as exc:
            logger.error(f"Redis JSON decode error [{key}]: {exc}")
            return None

    async def delete(self, key: str) -> bool:
        """Delete a key."""
        try:
            client = await self._get_client()
            result = await client.delete(key)
            return bool(result)
        except (ConnectionError, TimeoutError) as exc:
            logger.warning(f"Redis DELETE failed (connection): {exc}")
            return False
        except RedisError as exc:
            logger.error(f"Redis DELETE failed: {exc}")
            return False

    async def exists(self, key: str) -> bool:
        """Check if a key exists."""
        try:
            client = await self._get_client()
            result = await client.exists(key)
            return bool(result)
        except (ConnectionError, TimeoutError) as exc:
            logger.warning(f"Redis EXISTS failed (connection): {exc}")
            return False
        except RedisError as exc:
            logger.error(f"Redis EXISTS failed: {exc}")
            return False

    async def ttl(self, key: str) -> int:
        """Get time-to-live for a key."""
        try:
            client = await self._get_client()
            result = await client.ttl(key)
            return int(result) if result is not None else -2
        except (ConnectionError, TimeoutError) as exc:
            logger.warning(f"Redis TTL failed (connection): {exc}")
            return -2
        except RedisError as exc:
            logger.error(f"Redis TTL failed: {exc}")
            return -2

    async def ping(self) -> bool:
        """Ping Redis to check connection."""
        try:
            client = await self._get_client()
            result = await client.ping()
            return bool(result)
        except (ConnectionError, TimeoutError) as exc:
            logger.warning(f"Redis PING failed (connection): {exc}")
            return False
        except RedisError as exc:
            logger.error(f"Redis PING failed: {exc}")
            return False

    async def flushdb(self) -> bool:
        """Flush the database."""
        try:
            client = await self._get_client()
            await client.flushdb()
            return True
        except (ConnectionError, TimeoutError) as exc:
            logger.warning(f"Redis FLUSHDB failed (connection): {exc}")
            return False
        except RedisError as exc:
            logger.error(f"Redis FLUSHDB failed: {exc}")
            return False

    async def close(self) -> None:
        """Close the Redis connection."""
        if self._client:
            await self._client.close()
            self._client = None

    # ——— Domain-specific methods ———
    async def set_invite_token(
        self,
        token: str,
        user_id: int,
        email: str,
        organization_id: int,
        expiry_seconds: int = 172_800,
    ) -> bool:
        """Set an invite token with user data."""
        data = {
            "user_id": user_id,
            "email": email,
            "organization_id": organization_id,
            "attempts": 0,
        }
        return await self.set(f"invite_token:{token}", data, expiry_seconds)

    async def get_invite_token(self, token: str) -> Optional[dict]:
        """Get invite token data."""
        return await self.get_json(f"invite_token:{token}")

    async def delete_invite_token(self, token: str) -> bool:
        """Delete an invite token."""
        return await self.delete(f"invite_token:{token}")

    async def increment_verification_attempt(self, token: str) -> int:
        """Increment verification attempts for a token."""
        data = await self.get_invite_token(token) or {}
        attempts = data.get("attempts", 0) + 1
        data["attempts"] = attempts
        ttl = await self.ttl(f"invite_token:{token}")
        expiry = ttl if ttl > 0 else 172_800
        await self.set(f"invite_token:{token}", data, expiry)
        return attempts


# Singleton
_redis_instance: Optional[RedisClient] = None


def get_redis_client(settings: Settings) -> RedisClient:
    """Get or create the singleton Redis client instance."""
    global _redis_instance
    if _redis_instance is None:
        _redis_instance = RedisClient(settings)
    return _redis_instance
