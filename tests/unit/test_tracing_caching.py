"""
Unit tests for distributed tracing and advanced caching.
"""

import asyncio
from unittest.mock import AsyncMock

import pytest

from app.core.config import Settings
from app.core.tracing.decorators import trace_function, trace_async_function
from app.core.tracing.tracing_service import TracingService
from app.infrastructure.cache.decorators import cached, CacheManager
from app.infrastructure.cache.multi_level_cache import (
    MultiLevelCache,
    L1Cache,
    CacheStrategy,
)


class TestTracingService:
    """Test distributed tracing service."""

    @pytest.fixture
    def settings(self):
        """Create test settings."""
        return Settings(
            TRACING_ENABLED=True,
            TRACING_SERVICE_NAME="test-service",
            TRACING_SERVICE_VERSION="1.0.0",
            TRACING_EXPORTER_TYPE="console",
            TRACING_SAMPLE_RATE=1.0,
        )

    @pytest.fixture
    def tracing_service(self, settings):
        """Create tracing service instance."""
        service = TracingService(settings)
        service.initialize()
        return service

    def test_tracing_service_initialization(self, settings):
        """Test tracing service initialization."""
        service = TracingService(settings)

        # Should not be initialized before calling initialize()
        assert not service._initialized

        # Initialize
        service.initialize()
        assert service._initialized
        assert service.config.service_name == "test-service"
        assert service.config.enabled

    def test_tracing_service_disabled(self):
        """Test tracing service when disabled."""
        settings = Settings(TRACING_ENABLED=False)
        service = TracingService(settings)
        service.initialize()

        # Should not initialize when disabled
        assert not service._initialized

    def test_create_span(self, tracing_service):
        """Test span creation."""
        with tracing_service.create_span("test_span") as span:
            assert span is not None
            span.set_attribute("test", "value")

    def test_set_span_attribute(self, tracing_service):
        """Test setting span attributes."""
        with tracing_service.create_span("test_span") as span:
            tracing_service.set_span_attribute("test_key", "test_value")
            # Should not raise exception

    def test_add_span_event(self, tracing_service):
        """Test adding span events."""
        with tracing_service.create_span("test_span") as span:
            tracing_service.add_span_event("test_event", {"key": "value"})
            # Should not raise exception

    def test_health_check(self, tracing_service):
        """Test health check."""
        health = tracing_service.health_check()

        assert health["initialized"]
        assert health["enabled"]
        assert health["service_name"] == "test-service"
        assert health["exporter_type"] == "console"

    def test_trace_function_decorator(self, tracing_service):
        """Test function tracing decorator."""

        @trace_function(service=tracing_service, name="test_function")
        def test_func(x: int) -> int:
            return x * 2

        result = test_func(5)
        assert result == 10

    def test_trace_async_function_decorator(self, tracing_service):
        """Test async function tracing decorator."""

        @trace_async_function(service=tracing_service, name="test_async_function")
        async def test_async_func(x: int) -> int:
            await asyncio.sleep(0.01)
            return x * 3

        result = asyncio.run(test_async_func(7))
        assert result == 21

    def test_trace_function_with_exception(self, tracing_service):
        """Test function tracing with exception."""

        @trace_function(service=tracing_service, name="test_function_error")
        def test_func():
            raise ValueError("Test error")

        with pytest.raises(ValueError, match="Test error"):
            test_func()


class TestL1Cache:
    """Test L1 in-memory cache."""

    @pytest.fixture
    def l1_cache(self):
        """Create L1 cache instance."""
        return L1Cache(max_size=10, default_ttl=60)

    def test_set_and_get(self, l1_cache):
        """Test basic set and get operations."""
        l1_cache.set("key1", "value1")
        assert l1_cache.get("key1") == "value1"

    def test_get_nonexistent(self, l1_cache):
        """Test getting non-existent key."""
        assert l1_cache.get("nonexistent") is None

    def test_ttl_expiration(self, l1_cache):
        """Test TTL expiration."""
        l1_cache.set("key1", "value1", ttl_seconds=1)
        assert l1_cache.get("key1") == "value1"

        # Wait for expiration
        import time

        time.sleep(1.1)
        assert l1_cache.get("key1") is None

    def test_lru_eviction(self, l1_cache):
        """Test LRU eviction when cache is full."""
        # Fill cache to capacity
        for i in range(10):
            l1_cache.set(f"key{i}", f"value{i}")

        # Add one more to trigger eviction
        l1_cache.set("key10", "value10")

        # First key should be evicted
        assert l1_cache.get("key0") is None
        assert l1_cache.get("key10") == "value10"

    def test_delete(self, l1_cache):
        """Test key deletion."""
        l1_cache.set("key1", "value1")
        assert l1_cache.delete("key1")
        assert l1_cache.get("key1") is None
        assert not l1_cache.delete("nonexistent")

    def test_clear(self, l1_cache):
        """Test cache clearing."""
        l1_cache.set("key1", "value1")
        l1_cache.set("key2", "value2")
        l1_cache.clear()
        assert l1_cache.get("key1") is None
        assert l1_cache.get("key2") is None

    def test_metrics(self, l1_cache):
        """Test cache metrics."""
        l1_cache.set("key1", "value1")
        l1_cache.get("key1")  # Hit
        l1_cache.get("nonexistent")  # Miss

        metrics = l1_cache.get_metrics()
        assert metrics["metrics"]["l1_hits"] == 1
        assert metrics["metrics"]["l1_misses"] == 1
        assert metrics["metrics"]["l1_sets"] == 1
        assert metrics["size"] == 1


class TestMultiLevelCache:
    """Test multi-level cache service."""

    @pytest.fixture
    def settings(self):
        """Create test settings."""
        return Settings(
            CACHE_ENABLED=True,
            CACHE_L1_SIZE=100,
            CACHE_L1_TTL_SECONDS=300,
            CACHE_L2_ENABLED=True,
            CACHE_WRITE_BEHIND=False,
        )

    @pytest.fixture
    def mock_redis(self):
        """Create mock Redis client."""
        redis = AsyncMock()
        redis.get.return_value = None
        redis.set.return_value = True
        redis.delete.return_value = True
        redis.flushdb.return_value = True
        return redis

    @pytest.fixture
    async def multi_cache(self, settings, mock_redis):
        """Create multi-level cache instance."""
        cache = MultiLevelCache(settings, mock_redis)
        await cache.initialize()
        yield cache
        await cache.shutdown()

    @pytest.mark.asyncio
    async def test_get_cache_miss(self, multi_cache, mock_redis):
        """Test cache miss scenario."""
        # Setup Redis to return None (cache miss)
        mock_redis.get.return_value = None

        result = await multi_cache.get("test_key")
        assert result is None

        # Verify Redis was called
        mock_redis.get.assert_called_with("test_key")

    @pytest.mark.asyncio
    async def test_set_and_get_write_through(self, multi_cache, mock_redis):
        """Test write-through strategy."""
        success = await multi_cache.set(
            "test_key", "test_value", strategy=CacheStrategy.WRITE_THROUGH
        )
        assert success

        # Verify Redis was called
        mock_redis.set.assert_called()

        # Test retrieval
        mock_redis.get.return_value = '"test_value"'  # JSON serialized
        result = await multi_cache.get("test_key")
        assert result == "test_value"

    @pytest.mark.asyncio
    async def test_delete(self, multi_cache, mock_redis):
        """Test key deletion."""
        await multi_cache.set("test_key", "test_value")
        success = await multi_cache.delete("test_key")
        assert success

        # Verify Redis was called
        mock_redis.delete.assert_called_with("test_key")

    @pytest.mark.asyncio
    async def test_clear(self, multi_cache, mock_redis):
        """Test cache clearing."""
        success = await multi_cache.clear()
        assert success

        # Verify Redis was called
        mock_redis.flushdb.assert_called()

    @pytest.mark.asyncio
    async def test_cache_disabled(self, mock_redis):
        """Test behavior when cache is disabled."""
        settings = Settings(CACHE_ENABLED=False)
        cache = MultiLevelCache(settings, mock_redis)
        await cache.initialize()

        # Operations should return None/False when disabled
        result = await cache.get("test_key")
        assert result is None

        success = await cache.set("test_key", "test_value")
        assert not success

        await cache.shutdown()

    @pytest.mark.asyncio
    async def test_metrics(self, multi_cache):
        """Test cache metrics."""
        # Perform some operations
        await multi_cache.set("key1", "value1")
        await multi_cache.get("key1")
        await multi_cache.get("nonexistent")

        metrics = multi_cache.get_metrics()

        assert "l1_metrics" in metrics
        assert "l2_metrics" in metrics
        assert "overall_metrics" in metrics
        assert "settings" in metrics


class TestCacheDecorators:
    """Test cache decorators."""

    @pytest.fixture
    def mock_cache(self):
        """Create mock cache service."""
        cache = AsyncMock()
        cache.get.return_value = None
        cache.set.return_value = True
        return cache

    @pytest.mark.asyncio
    async def test_cached_decorator(self, mock_cache):
        """Test basic cached decorator."""

        @cached(cache_service=mock_cache, ttl_seconds=300)
        async def test_func(x: int) -> int:
            return x * 2

        # First call - cache miss
        result = await test_func(5)
        assert result == 10

        # Verify cache was called
        mock_cache.get.assert_called()
        mock_cache.set.assert_called()

    @pytest.mark.asyncio
    async def test_cached_decorator_cache_hit(self, mock_cache):
        """Test cached decorator with cache hit."""
        # Setup cache hit
        mock_cache.get.return_value = 20

        @cached(cache_service=mock_cache, ttl_seconds=300)
        async def test_func(x: int) -> int:
            return x * 2

        result = await test_func(5)
        assert result == 20

        # Verify set was not called on cache hit
        mock_cache.set.assert_not_called()

    @pytest.mark.asyncio
    async def test_cached_user_data_decorator(self, mock_cache):
        """Test user data caching decorator."""
        from app.infrastructure.cache.decorators import cached_user_data

        @cached_user_data(cache_service=mock_cache, ttl_hours=1)
        async def get_user_profile(user_id: int):
            return {"id": user_id, "name": f"User {user_id}"}

        result = await get_user_profile(123)
        assert result["id"] == 123
        assert result["name"] == "User 123"

        # Verify cache key includes user ID
        mock_cache.get.assert_called()
        cache_key = mock_cache.get.call_args[0][0]
        assert "123" in cache_key
        assert "profile" in cache_key

    @pytest.mark.asyncio
    async def test_cache_manager_invalidate_user_cache(self, mock_cache):
        """Test cache manager user cache invalidation."""
        mock_cache.invalidate_pattern.return_value = 5

        manager = CacheManager(mock_cache)
        invalidated = await manager.invalidate_user_cache(123)

        # Depends on implementation, assumes 3 patterns invalidated
        # If each call returns 5, total is 15
        assert invalidated == 15
        mock_cache.invalidate_pattern.assert_called()


class TestIntegration:
    """Integration tests for tracing and caching."""

    @pytest.mark.asyncio
    async def test_tracing_with_caching(self):
        """Test tracing integration with caching."""
        settings = Settings(
            TRACING_ENABLED=True,
            TRACING_EXPORTER_TYPE="console",
            CACHE_ENABLED=True,
            CACHE_L2_ENABLED=False,
        )

        # Create services
        tracing_service = TracingService(settings)
        tracing_service.initialize()

        cache = MultiLevelCache(settings, None)
        await cache.initialize()

        # Test function with both tracing and caching
        @trace_async_function(service=tracing_service, name="test_integration")
        @cached(cache_service=cache, ttl_seconds=60)
        async def test_function(x: int) -> int:
            await asyncio.sleep(0.01)
            return x * 2

        # Execute function
        result = await test_function(5)
        assert result == 10

        # Verify tracing context
        trace_id = tracing_service.get_trace_id()
        span_id = tracing_service.get_span_id()

        # Should have trace context after function execution
        assert trace_id is not None
        assert span_id is not None

        # Cleanup
        await cache.shutdown()
        tracing_service.shutdown()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
