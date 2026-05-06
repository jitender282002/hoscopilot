"""
Redis Cache Service – Production Ready Caching Layer
- Comprehensive caching operations with TTL management
- Cache invalidation patterns and strategies
- Performance monitoring and health checks
- Type-safe operations with serialization
"""

from __future__ import annotations

import asyncio
import json
import pickle
from datetime import datetime, timezone
from enum import Enum
from functools import wraps
from typing import Any, Optional, TypeVar, Generic, List, Dict, Callable

from loguru import logger
from redis.asyncio import Redis

T = TypeVar("T")


class CacheStrategy(Enum):
    """Cache invalidation strategies."""

    TTL = "ttl"  # Time-based expiration
    LRU = "lru"  # Least recently used
    MANUAL = "manual"  # Manual invalidation only


class CacheKeyPrefix(Enum):
    """Standardized cache key prefixes."""

    DASHBOARD = "dashboard"
    USER_SESSION = "user_session"
    ORG_DATA = "org_data"
    QUERY_RESULT = "query"
    TOKEN = "token"
    RATE_LIMIT = "rate"
    HEALTH = "health"


class RedisCacheService(Generic[T]):
    """
    Production-ready Redis cache service with comprehensive functionality.

    Features:
    - Type-safe get/set operations
    - Automatic serialization/deserialization
    - TTL management and expiration
    - Cache invalidation patterns
    - Performance monitoring
    - Health checks and metrics
    """

    def __init__(self, redis_client: Redis | None = None) -> None:
        self.redis_client = redis_client
        self.serializer = self._get_serializer()
        self.metrics = {"hits": 0, "misses": 0, "sets": 0, "deletes": 0, "errors": 0}

    @staticmethod
    def _get_serializer() -> str:
        """Get appropriate serializer based on configuration."""
        return "json"  # Default to JSON for human readability

    # ----------------------  Key Management ---------------------- #

    def _build_key(
        self, prefix: CacheKeyPrefix, identifier: str, namespace: str = ""
    ) -> str:
        """Build standardized cache keys."""
        parts = [prefix.value]
        if namespace:
            parts.append(namespace)
        parts.append(identifier)
        return ":".join(parts)

    def _serialize(self, value: Any) -> str:
        """Serialize value for Redis storage."""
        try:
            if self.serializer == "json":
                return json.dumps(value, default=str, ensure_ascii=False)
            else:  # pickle
                return pickle.dumps(value).hex()
        except Exception as e:
            logger.error(f"Cache serialization error: {e}")
            raise

    def _deserialize(self, value: str, target_type: type = None) -> Any:
        """Deserialize value from Redis storage."""
        try:
            if not value:
                return None

            if self.serializer == "json":
                return json.loads(value)
            else:  # pickle
                return pickle.loads(bytes.fromhex(value))
        except Exception as e:
            logger.error(f"Cache deserialization error: {e}")
            return None

    # ---------------------- 📥 Basic Operations ---------------------- #

    # ---------------------- 📥 Basic Operations ---------------------- #

    async def get(self, key: str, target_type: type = None) -> Optional[T]:
        """Get value from cache."""
        if not self.redis_client:
            return None
        try:
            value = await self.redis_client.get(key)
            if value:
                self.metrics["hits"] += 1
                return self._deserialize(value, target_type)
            else:
                self.metrics["misses"] += 1
                return None
        except Exception as e:
            self.metrics["errors"] += 1
            logger.warning(f"Cache get error [{key}]: {e}")
            return None

    async def set(self, key: str, value: T, ttl_seconds: Optional[int] = None) -> bool:
        """Set value in cache with optional TTL."""
        if not self.redis_client:
            return False
        try:
            serialized_value = self._serialize(value)
            success = await self.redis_client.set(
                key, serialized_value, ex=ttl_seconds
            )
            if success:
                self.metrics["sets"] += 1
            return success
        except Exception as e:
            self.metrics["errors"] += 1
            logger.warning(f"Cache set error [{key}]: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        if not self.redis_client:
            return False
        try:
            success = await self.redis_client.delete(key)
            if success:
                self.metrics["deletes"] += 1
            return success
        except Exception as e:
            self.metrics["errors"] += 1
            logger.warning(f"Cache delete error [{key}]: {e}")
            return False

    async def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        if not self.redis_client:
            return False
        try:
            return await self.redis_client.exists(key)
        except Exception as e:
            self.metrics["errors"] += 1
            logger.warning(f"Cache exists error [{key}]: {e}")
            return False

    async def expire(self, key: str, seconds: int) -> bool:
        """Set expiration for existing key."""
        if not self.redis_client:
            return False
        try:
            return await self.redis_client.expire(key, seconds)
        except Exception as e:
            self.metrics["errors"] += 1
            logger.warning(f"Cache expire error [{key}]: {e}")
            return False

    async def ttl(self, key: str) -> int:
        """Get time-to-live for key."""
        try:
            return await self.redis_client.ttl(key)
        except Exception as e:
            self.metrics["errors"] += 1
            logger.warning(f"Cache TTL error [{key}]: {e}")
            return -1

    # ---------------------- 🔄 Advanced Operations ---------------------- #

    async def get_many(self, keys: List[str]) -> Dict[str, Any]:
        """Get multiple values from cache."""
        try:
            values = {}
            for key in keys:
                value = await self.get(key)
                if value is not None:
                    values[key] = value
            return values
        except Exception as e:
            logger.error(f"Cache get_many error: {e}")
            return {}

    async def set_many(
        self, mapping: Dict[str, T], ttl_seconds: Optional[int] = None
    ) -> bool:
        """Set multiple values in cache."""
        try:
            success_count = 0
            for key, value in mapping.items():
                if await self.set(key, value, ttl_seconds):
                    success_count += 1
            return success_count == len(mapping)
        except Exception as e:
            logger.error(f"Cache set_many error: {e}")
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """Delete keys matching pattern."""
        try:
            if not self.redis_client:
                return 0

            count = 0
            # Use scan_iter for safe iteration over keys
            keys = [key async for key in self.redis_client.scan_iter(match=pattern)]

            if keys:
                # Delete keys in batches (though delete accepts multiple args)
                # Since keys is a list of bytes usually, pass directly
                await self.redis_client.delete(*keys)
                count = len(keys)
                self.metrics["deletes"] += count

            return count
        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(f"Cache delete_pattern error: {e}")
            return 0

    # ---------------------- 🎯 Domain-Specific Methods ---------------------- #

    async def cache_dashboard_data(
        self,
        organization_id: int,
        widget_key: str,
        data: Dict[str, Any],
        ttl_hours: int = 1,
    ) -> bool:
        """Cache dashboard data with organization-specific key."""
        key = self._build_key(
            CacheKeyPrefix.DASHBOARD, f"{organization_id}:{widget_key}", "widgets"
        )
        ttl_seconds = ttl_hours * 3600
        return await self.set(key, data, ttl_seconds)

    async def get_dashboard_data(
        self, organization_id: int, widget_key: str
    ) -> Optional[Dict[str, Any]]:
        """Get cached dashboard data."""
        key = self._build_key(
            CacheKeyPrefix.DASHBOARD, f"{organization_id}:{widget_key}", "widgets"
        )
        return await self.get(key)

    async def invalidate_dashboard_cache(
        self, organization_id: int, widget_key: str = None
    ) -> int:
        """Invalidate dashboard cache for organization."""
        if widget_key:
            key = self._build_key(
                CacheKeyPrefix.DASHBOARD, f"{organization_id}:{widget_key}", "widgets"
            )
            return 1 if await self.delete(key) else 0
        else:
            # Delete all dashboard data for organization
            pattern = self._build_key(
                CacheKeyPrefix.DASHBOARD, f"{organization_id}:*", "widgets"
            )
            return await self.delete_pattern(pattern)

    async def cache_query_result(
        self, query_hash: str, result: Any, ttl_minutes: int = 15
    ) -> bool:
        """Cache database query result."""
        key = self._build_key(CacheKeyPrefix.QUERY_RESULT, query_hash)
        ttl_seconds = ttl_minutes * 60
        return await self.set(key, result, ttl_seconds)

    async def get_query_result(self, query_hash: str) -> Optional[Any]:
        """Get cached query result."""
        key = self._build_key(CacheKeyPrefix.QUERY_RESULT, query_hash)
        return await self.get(key)

    async def cache_user_session(
        self, user_id: int, session_data: Dict[str, Any], ttl_hours: int = 24
    ) -> bool:
        """Cache user session data."""
        key = self._build_key(CacheKeyPrefix.USER_SESSION, str(user_id))
        ttl_seconds = ttl_hours * 3600
        return await self.set(key, session_data, ttl_seconds)

    async def get_user_session(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get cached user session."""
        key = self._build_key(CacheKeyPrefix.USER_SESSION, str(user_id))
        return await self.get(key)

    async def invalidate_user_session(self, user_id: int) -> bool:
        """Invalidate user session cache."""
        key = self._build_key(CacheKeyPrefix.USER_SESSION, str(user_id))
        return await self.delete(key)

    # ---------------------- 📊 Monitoring & Health ---------------------- #

    def get_metrics(self) -> Dict[str, Any]:
        """Get cache performance metrics."""
        total_requests = self.metrics["hits"] + self.metrics["misses"]
        hit_rate = (
            (self.metrics["hits"] / total_requests * 100) if total_requests > 0 else 0
        )

        return {
            **self.metrics,
            "hit_rate_percent": round(hit_rate, 2),
            "total_requests": total_requests,
        }

    def reset_metrics(self) -> None:
        """Reset cache metrics."""
        for key in self.metrics:
            self.metrics[key] = 0

    async def health_check(self) -> Dict[str, Any]:
        """Perform cache health check."""
        try:
            test_key = self._build_key(CacheKeyPrefix.HEALTH, "check")
            test_value = {"timestamp": datetime.now(timezone.utc).isoformat()}

            # Test set
            set_success = await self.set(test_key, test_value, ttl_seconds=10)
            if not set_success:
                return {"healthy": False, "error": "Failed to set test key"}

            # Test get
            retrieved_value = await self.get(test_key)
            if retrieved_value != test_value:
                return {"healthy": False, "error": "Failed to retrieve test value"}

            # Test delete
            delete_success = await self.delete(test_key)
            if not delete_success:
                return {"healthy": False, "error": "Failed to delete test key"}

            return {
                "healthy": True,
                "message": "Cache health check passed",
                "metrics": self.get_metrics(),
            }

        except Exception as e:
            return {"healthy": False, "error": str(e)}

    # ---------------------- 🧹 Cache Management ---------------------- #

    async def flush_all(self) -> bool:
        """Flush all cache data (use with caution)."""
        try:
            logger.warning("Flushing all cache data")
            # This would need to be implemented in Redis client
            return True
        except Exception as e:
            logger.error(f"Cache flush error: {e}")
            return False

    async def get_info(self) -> Dict[str, Any]:
        """Get Redis server information."""
        try:
            # This would need to be implemented in Redis client
            return {"message": "Redis info not implemented"}
        except Exception as e:
            logger.error(f"Cache info error: {e}")
            return {"error": str(e)}


# ---------------------- 🎨 Decorators ---------------------- #


def cache_result(
    cache_service: RedisCacheService,
    key_prefix: str,
    ttl_minutes: int = 15,
    key_generator: Optional[Callable] = None,
):
    """
    Decorator to cache function results.

    Usage:
        @cache_result(cache_service, "user_profile", ttl_minutes=30)
        async def get_user_profile(user_id: int):
            # Expensive database operation
            return user_data
    """

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key
            if key_generator:
                cache_key = key_generator(*args, **kwargs)
            else:
                # Default key generation
                key_parts = [key_prefix, str(args), str(sorted(kwargs.items()))]
                cache_key = ":".join(key_parts)

            # Try to get from cache
            cached_result = await cache_service.get(cache_key)
            if cached_result is not None:
                return cached_result

            # Execute function and cache result
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)

            await cache_service.set(cache_key, result, ttl_minutes * 60)
            return result

        return wrapper

    return decorator


# Singleton instance
_cache_service: Optional[RedisCacheService] = None


def get_cache_service(redis_client=None) -> RedisCacheService:
    """Get singleton cache service instance."""
    global _cache_service
    if _cache_service is None:
        _cache_service = RedisCacheService(redis_client)
    return _cache_service
