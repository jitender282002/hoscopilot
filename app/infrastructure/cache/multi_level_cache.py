"""
Multi-Level Cache Service with Advanced Strategies
- L1 (in-memory) + L2 (Redis) caching
- Write-through and write-behind patterns
- Cache warming and preloading
- Intelligent invalidation strategies
- Performance monitoring and metrics
"""

from __future__ import annotations

import asyncio
import json
import pickle
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, TypeVar, Generic, Callable

from loguru import logger
from redis.asyncio import Redis

from app.core.config import Settings

T = TypeVar("T")


class CacheStrategy(Enum):
    """Cache write strategies."""

    WRITE_THROUGH = "write_through"  # Write to both L1 and L2 immediately
    WRITE_BEHIND = "write_behind"  # Write to L1, batch write to L2 later
    WRITE_AROUND = "write_around"  # Write directly to L2, bypass L1
    CACHE_ASIDE = "cache_aside"  # Application manages cache explicitly


class InvalidationStrategy(Enum):
    """Cache invalidation strategies."""

    TTL = "ttl"  # Time-based expiration
    MANUAL = "manual"  # Manual invalidation only
    EVENT_DRIVEN = "event_driven"  # Event-based invalidation
    LRU = "lru"  # Least recently used eviction


@dataclass
class CacheEntry(Generic[T]):
    """Cache entry with metadata."""

    value: T
    created_at: float
    last_accessed: float
    access_count: int = 0
    ttl_seconds: Optional[int] = None
    size_bytes: int = 0

    @property
    def is_expired(self) -> bool:
        """Check if entry is expired."""
        if self.ttl_seconds is None:
            return False
        return (time.time() - self.created_at) > self.ttl_seconds

    @property
    def age_seconds(self) -> float:
        """Get age of entry in seconds."""
        return time.time() - self.created_at


@dataclass
class CacheMetrics:
    """Cache performance metrics."""

    l1_hits: int = 0
    l1_misses: int = 0
    l2_hits: int = 0
    l2_misses: int = 0
    l1_sets: int = 0
    l2_sets: int = 0
    l1_deletes: int = 0
    l2_deletes: int = 0
    write_behind_batches: int = 0
    write_behind_failures: int = 0
    evictions: int = 0
    errors: int = 0

    @property
    def total_requests(self) -> int:
        """Total cache requests."""
        return self.l1_hits + self.l1_misses + self.l2_hits + self.l2_misses

    @property
    def l1_hit_rate(self) -> float:
        """L1 cache hit rate."""
        l1_requests = self.l1_hits + self.l1_misses
        return (self.l1_hits / l1_requests * 100) if l1_requests > 0 else 0.0

    @property
    def l2_hit_rate(self) -> float:
        """L2 cache hit rate."""
        l2_requests = self.l2_hits + self.l2_misses
        return (self.l2_hits / l2_requests * 100) if l2_requests > 0 else 0.0

    @property
    def overall_hit_rate(self) -> float:
        """Overall cache hit rate."""
        hits = self.l1_hits + self.l2_hits
        return (hits / self.total_requests * 100) if self.total_requests > 0 else 0.0

    def reset(self) -> None:
        """Reset all metrics."""
        for field in self.__dataclass_fields__:
            setattr(self, field, 0)


class L1Cache(Generic[T]):
    """L1 in-memory cache with LRU eviction."""

    def __init__(self, max_size: int = 1000, default_ttl: int = 300) -> None:
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: OrderedDict[str, CacheEntry[T]] = OrderedDict()
        self._lock = threading.RLock()
        self._metrics = CacheMetrics()

    def get(self, key: str) -> Optional[T]:
        """Get value from L1 cache."""
        with self._lock:
            entry = self._cache.get(key)

            if entry is None:
                self._metrics.l1_misses += 1
                return None

            if entry.is_expired:
                del self._cache[key]
                self._metrics.l1_misses += 1
                self._metrics.evictions += 1
                return None

            # Update access information
            entry.last_accessed = time.time()
            entry.access_count += 1

            # Move to end (most recently used)
            self._cache.move_to_end(key)

            self._metrics.l1_hits += 1
            return entry.value

    def set(self, key: str, value: T, ttl_seconds: Optional[int] = None) -> bool:
        """Set value in L1 cache."""
        with self._lock:
            try:
                ttl = ttl_seconds or self.default_ttl
                size_bytes = len(pickle.dumps(value))

                entry = CacheEntry(
                    value=value,
                    created_at=time.time(),
                    last_accessed=time.time(),
                    access_count=1,
                    ttl_seconds=ttl,
                    size_bytes=size_bytes,
                )

                # Evict if necessary
                if len(self._cache) >= self.max_size and key not in self._cache:
                    self._evict_lru()

                self._cache[key] = entry
                self._metrics.l1_sets += 1
                return True

            except Exception as e:
                self._metrics.errors += 1
                logger.error(f"L1 cache set error [{key}]: {e}")
                return False

    def delete(self, key: str) -> bool:
        """Delete key from L1 cache."""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                self._metrics.l1_deletes += 1
                return True
            return False

    def clear(self) -> None:
        """Clear all entries from L1 cache."""
        with self._lock:
            self._cache.clear()
            self._metrics.l1_deletes += len(self._cache)

    def _evict_lru(self) -> None:
        """Evict least recently used entry."""
        if self._cache:
            key, entry = self._cache.popitem(last=False)
            self._metrics.evictions += 1
            logger.debug(f"Evicted L1 cache entry: {key}")

    def get_metrics(self) -> Dict[str, Any]:
        """Get L1 cache metrics."""
        with self._lock:
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "metrics": self._metrics.__dict__,
                "memory_usage_bytes": sum(
                    entry.size_bytes for entry in self._cache.values()
                ),
            }

    def cleanup_expired(self) -> int:
        """Clean up expired entries."""
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items() if entry.is_expired
            ]

            for key in expired_keys:
                del self._cache[key]
                self._metrics.evictions += 1

            return len(expired_keys)


class MultiLevelCache(Generic[T]):
    """
    Multi-level cache service with L1 (memory) and L2 (Redis) layers.

    Features:
    - Configurable write strategies
    - Automatic cache warming
    - Performance monitoring
    - Intelligent invalidation
    - Background cleanup
    """

    def __init__(
        self, settings: Settings, redis_client: Optional[Redis] = None
    ) -> None:
        self.settings = settings
        self.redis_client = redis_client
        self.l1_cache = L1Cache[T](
            max_size=settings.CACHE_L1_SIZE,
            default_ttl=settings.CACHE_L1_TTL_SECONDS,
        )
        self.metrics = CacheMetrics()
        self.write_behind_queue: List[Dict[str, Any]] = []
        self.write_behind_lock = asyncio.Lock()
        self._write_behind_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        self._running = False

    async def initialize(self) -> None:
        """Initialize cache service and start background tasks."""
        if not self.settings.CACHE_ENABLED:
            logger.info("Caching is disabled")
            return

        self._running = True

        # Start background tasks
        if self.settings.CACHE_WRITE_BEHIND:
            self._write_behind_task = asyncio.create_task(self._write_behind_worker())

        self._cleanup_task = asyncio.create_task(self._cleanup_worker())

        logger.info("Multi-level cache initialized")

    async def shutdown(self) -> None:
        """Shutdown cache service and cleanup resources."""
        self._running = False

        # Cancel background tasks
        tasks = [self._write_behind_task, self._cleanup_task]
        for task in tasks:
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    logger.debug(
                        f"Task {task.get_name() if task else 'unknown'} was cancelled during shutdown"
                    )

        # Flush write-behind queue
        if self.write_behind_queue:
            await self._flush_write_behind_queue()

        logger.info("Multi-level cache shutdown completed")

    async def get(self, key: str) -> Optional[T]:
        """Get value from cache (L1 first, then L2)."""
        if not self.settings.CACHE_ENABLED:
            return None

        # Try L1 cache first
        value = self.l1_cache.get(key)
        if value is not None:
            return value

        # Try L2 cache (Redis)
        if self.settings.CACHE_L2_ENABLED and self.redis_client:
            try:
                l2_value = await self.redis_client.get(key)
                if l2_value is not None:
                    # Deserialize and populate L1
                    deserialized_value = self._deserialize(l2_value)
                    try:
                        # Deserialize and populate L1
                        deserialized_value = self._deserialize(l2_value)
                        if deserialized_value is not None:
                            # Populate L1 cache
                            self.l1_cache.set(key, deserialized_value)
                            self.metrics.l2_hits += 1
                            return deserialized_value
                        else:
                            # Log if deserialization resulted in None
                            logger.warning(
                                f"L2 cache deserialization returned None for key: {key}"
                            )
                    except Exception as inner_e:
                        self.metrics.errors += 1
                        logger.error(
                            f"L2 cache deserialization error for key [{key}]: {inner_e}"
                        )
                else:
                    self.metrics.l2_misses += 1
            except Exception as e:
                self.metrics.errors += 1
                logger.error(f"L2 cache get error [{key}]: {e}")

        return None

    async def set(
        self,
        key: str,
        value: T,
        ttl_seconds: Optional[int] = None,
        strategy: Optional[CacheStrategy] = None,
    ) -> bool:
        """Set value in cache using specified strategy."""
        if not self.settings.CACHE_ENABLED:
            return False

        strategy = strategy or self._get_default_strategy()

        try:
            if strategy == CacheStrategy.WRITE_THROUGH:
                return await self._write_through(key, value, ttl_seconds)
            elif strategy == CacheStrategy.WRITE_BEHIND:
                return await self._write_behind(key, value, ttl_seconds)
            elif strategy == CacheStrategy.WRITE_AROUND:
                return await self._write_around(key, value, ttl_seconds)
            else:  # CACHE_ASIDE
                return await self._cache_aside(key, value, ttl_seconds)

        except Exception as e:
            self.metrics.errors += 1
            logger.error(f"Cache set error [{key}]: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete key from both cache levels."""
        if not self.settings.CACHE_ENABLED:
            return False

        success = True

        # Delete from L1
        if not self.l1_cache.delete(key):
            success = False

        # Delete from L2
        if self.settings.CACHE_L2_ENABLED and self.redis_client:
            try:
                await self.redis_client.delete(key)
                self.metrics.l2_deletes += 1
            except Exception as e:
                self.metrics.errors += 1
                logger.error(f"L2 cache delete error [{key}]: {e}")
                success = False

        return success

    async def clear(self) -> bool:
        """Clear all cache entries."""
        if not self.settings.CACHE_ENABLED:
            return False

        success = True

        # Clear L1
        self.l1_cache.clear()

        # Clear L2
        if self.settings.CACHE_L2_ENABLED and self.redis_client:
            try:
                await self.redis_client.flushdb()
                self.metrics.l2_deletes += 1
            except Exception as e:
                self.metrics.errors += 1
                logger.error(f"L2 cache clear error: {e}")
                success = False

        return success

    async def warm_cache(
        self,
        keys: List[str],
        loader: Callable[[str], Any],
        ttl_seconds: Optional[int] = None,
    ) -> int:
        """Warm cache with preloaded data."""
        if not self.settings.CACHE_ENABLED:
            return 0

        warmed_count = 0

        for key in keys:
            try:
                # Check if already cached
                if await self.get(key) is not None:
                    continue

                # Load data
                value = await self._call_async(loader, key)
                if value is not None:
                    await self.set(key, value, ttl_seconds)
                    warmed_count += 1

            except Exception as e:
                self.metrics.errors += 1
                logger.error(f"Cache warming error [{key}]: {e}")

        logger.info(f"Warmed {warmed_count} cache entries")
        return warmed_count

    async def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate keys matching pattern."""
        if not self.settings.CACHE_ENABLED:
            return 0

        invalidated_count = 0

        # Invalidate from L1 (simple pattern matching)
        l1_keys = list(self.l1_cache._cache.keys())
        for key in l1_keys:
            if self._match_pattern(key, pattern):
                self.l1_cache.delete(key)
                invalidated_count += 1

        # Invalidate from L2 (Redis pattern matching)
        if self.settings.CACHE_L2_ENABLED and self.redis_client:
            try:
                # Use scan_iter for efficient pattern matching
                l2_keys = [
                    key async for key in self.redis_client.scan_iter(match=pattern)
                ]
                if l2_keys:
                    await self.redis_client.delete(*l2_keys)
                    invalidated_count += len(l2_keys)
                    self.metrics.l2_deletes += len(l2_keys)
            except Exception as e:
                self.metrics.errors += 1
                logger.error(f"L2 pattern invalidation error: {e}")

        return invalidated_count

    def get_metrics(self) -> Dict[str, Any]:
        """Get comprehensive cache metrics."""
        l1_metrics = self.l1_cache.get_metrics()

        return {
            "l1_metrics": l1_metrics,
            "l2_metrics": {
                "enabled": self.settings.CACHE_L2_ENABLED,
                "hits": self.metrics.l2_hits,
                "misses": self.metrics.l2_misses,
                "sets": self.metrics.l2_sets,
                "deletes": self.metrics.l2_deletes,
            },
            "overall_metrics": {
                "total_requests": self.metrics.total_requests,
                "overall_hit_rate": self.metrics.overall_hit_rate,
                "write_behind_queue_size": len(self.write_behind_queue),
                "write_behind_batches": self.metrics.write_behind_batches,
                "write_behind_failures": self.metrics.write_behind_failures,
                "errors": self.metrics.errors,
                "evictions": self.metrics.evictions,
            },
            "settings": {
                "enabled": self.settings.CACHE_ENABLED,
                "strategy": self._get_default_strategy().value,
                "l1_size": self.settings.CACHE_L1_SIZE,
                "l1_ttl": self.settings.CACHE_L1_TTL_SECONDS,
                "l2_enabled": self.settings.CACHE_L2_ENABLED,
                "write_behind": self.settings.CACHE_WRITE_BEHIND,
            },
        }

    # Private methods

    def _get_default_strategy(self) -> CacheStrategy:
        """Get default cache strategy from settings."""
        if self.settings.CACHE_WRITE_BEHIND:
            return CacheStrategy.WRITE_BEHIND
        return CacheStrategy.WRITE_THROUGH

    async def _write_through(
        self, key: str, value: T, ttl_seconds: Optional[int]
    ) -> bool:
        """Write-through strategy: write to both levels immediately."""
        # Write to L1
        l1_success = self.l1_cache.set(key, value, ttl_seconds)

        # Write to L2
        l2_success = True
        if self.settings.CACHE_L2_ENABLED and self.redis_client:
            try:
                serialized_value = self._serialize(value)
                await self.redis_client.set(key, serialized_value, ex=ttl_seconds)
                self.metrics.l2_sets += 1
            except Exception as e:
                self.metrics.errors += 1
                logger.error(f"L2 write-through error [{key}]: {e}")
                l2_success = False

        return l1_success and l2_success

    async def _write_behind(
        self, key: str, value: T, ttl_seconds: Optional[int]
    ) -> bool:
        """Write-behind strategy: write to L1, queue for L2."""
        # Write to L1 immediately
        l1_success = self.l1_cache.set(key, value, ttl_seconds)

        if not l1_success:
            return False

        # Queue for L2 write
        async with self.write_behind_lock:
            self.write_behind_queue.append(
                {
                    "key": key,
                    "value": value,
                    "ttl_seconds": ttl_seconds,
                    "timestamp": time.time(),
                }
            )

        return True

    async def _write_around(
        self, key: str, value: T, ttl_seconds: Optional[int]
    ) -> bool:
        """Write-around strategy: write directly to L2, bypass L1."""
        # Don't write to L1
        l2_success = True

        if self.settings.CACHE_L2_ENABLED and self.redis_client:
            try:
                serialized_value = self._serialize(value)
                await self.redis_client.set(key, serialized_value, ex=ttl_seconds)
                self.metrics.l2_sets += 1
            except Exception as e:
                self.metrics.errors += 1
                logger.error(f"L2 write-around error [{key}]: {e}")
                l2_success = False

        return l2_success

    async def _cache_aside(
        self, key: str, value: T, ttl_seconds: Optional[int]
    ) -> bool:
        """Cache-aside strategy: application manages cache explicitly."""
        # Write to both levels
        return await self._write_through(key, value, ttl_seconds)

    async def _write_behind_worker(self) -> None:
        """Background worker for write-behind queue processing."""
        logger.info("Write-behind worker started")

        while self._running:
            try:
                await asyncio.sleep(1.0)  # Process every second

                if self.write_behind_queue:
                    await self._flush_write_behind_queue()

            except asyncio.CancelledError:
                logger.debug("Write-behind worker cancelled")
                break
            except Exception as e:
                self.metrics.errors += 1
                logger.error(f"Write-behind worker error: {e}")

    async def _flush_write_behind_queue(self) -> None:
        """Flush write-behind queue to L2 cache."""
        if not self.settings.CACHE_L2_ENABLED or not self.redis_client:
            return

        async with self.write_behind_lock:
            if not self.write_behind_queue:
                return

            batch_size = min(
                self.settings.CACHE_WRITE_BEHIND_BATCH_SIZE,
                len(self.write_behind_queue),
            )
            batch = self.write_behind_queue[:batch_size]
            self.write_behind_queue = self.write_behind_queue[batch_size:]

        try:
            # Process batch
            for item in batch:
                key = item["key"]
                value = item["value"]
                ttl_seconds = item["ttl_seconds"]

                serialized_value = self._serialize(value)
                await self.redis_client.set(key, serialized_value, ex=ttl_seconds)
                self.metrics.l2_sets += 1

            self.metrics.write_behind_batches += 1

        except Exception as e:
            self.metrics.write_behind_failures += 1
            self.metrics.errors += 1
            logger.error(f"Write-behind batch error: {e}")

            # Re-add failed items to queue
            async with self.write_behind_lock:
                self.write_behind_queue = batch + self.write_behind_queue

    async def _cleanup_worker(self) -> None:
        """Background worker for cache cleanup."""
        logger.info("Cache cleanup worker started")

        while self._running:
            try:
                await asyncio.sleep(60.0)  # Cleanup every minute

                # Cleanup expired L1 entries
                expired_count = self.l1_cache.cleanup_expired()
                if expired_count > 0:
                    logger.debug(f"Cleaned up {expired_count} expired L1 entries")

            except asyncio.CancelledError:
                logger.debug("Cleanup worker cancelled")
                break
            except Exception as e:
                self.metrics.errors += 1
                logger.error(f"Cleanup worker error: {e}")

    def _serialize(self, value: T) -> str:
        """Serialize value for storage."""
        try:
            if self.settings.CACHE_SERIALIZER == "json":
                return json.dumps(value, default=str, ensure_ascii=False)
            else:  # pickle
                return pickle.dumps(value).hex()
        except Exception as e:
            logger.error(f"Cache serialization error: {e}")
            raise

    def _deserialize(self, value: str) -> Optional[T]:
        """Deserialize value from storage."""
        try:
            if not value:
                return None

            if self.settings.CACHE_SERIALIZER == "json":
                return json.loads(value)
            else:  # pickle
                return pickle.loads(bytes.fromhex(value))
        except Exception as e:
            logger.error(f"Cache deserialization error: {e}")
            return None

    def _match_pattern(self, key: str, pattern: str) -> bool:
        """Simple pattern matching for cache keys."""
        # This is a simple implementation - could be enhanced with regex
        return pattern.replace("*", "") in key

    async def _call_async(self, func: Callable, *args) -> Any:
        """Call function synchronously or asynchronously."""
        if asyncio.iscoroutinefunction(func):
            return await func(*args)
        else:
            return func(*args)


# Singleton instance
_multi_level_cache: Optional[MultiLevelCache] = None


def get_multi_level_cache(
    settings: Settings, redis_client: Optional[Redis] = None
) -> MultiLevelCache:
    """Get singleton multi-level cache instance."""
    global _multi_level_cache
    if _multi_level_cache is None:
        _multi_level_cache = MultiLevelCache(settings, redis_client)
    return _multi_level_cache
