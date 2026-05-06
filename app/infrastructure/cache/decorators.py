"""
Advanced Caching Decorators
- Multi-level cache integration
- Intelligent key generation
- Cache invalidation strategies
- Performance monitoring
- Async and sync function support
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass
from functools import wraps
from typing import Any, Callable, List, Optional, TypeVar, Awaitable

from loguru import logger

from .multi_level_cache import MultiLevelCache, CacheStrategy

F = TypeVar("F", Callable[..., Any], Callable[..., Awaitable[Any]])


@dataclass
class CacheConfig:
    """Configuration for cache decorators."""
    ttl_seconds: int = 300
    strategy: CacheStrategy = CacheStrategy.WRITE_THROUGH
    key_prefix: str = ""
    key_generator: Optional[Callable] = None
    exclude_args: Optional[List[str]] = None
    include_result: bool = False
    invalidate_on: Optional[List[str]] = None
    warm_cache: bool = False
    cache_keys: Optional[List[str]] = None


def cached(
    cache_service: MultiLevelCache,
    ttl_seconds: int = 300,
    strategy: CacheStrategy = CacheStrategy.WRITE_THROUGH,
    key_prefix: str = "",
    key_generator: Optional[Callable] = None,
    exclude_args: Optional[List[str]] = None,
    include_result: bool = False,
    invalidate_on: Optional[List[str]] = None,
):
    """
    Advanced caching decorator for functions.

    Args:
        cache_service: MultiLevelCache instance
        ttl_seconds: Time-to-live in seconds
        strategy: Cache write strategy
        key_prefix: Prefix for cache keys
        key_generator: Custom key generation function
        exclude_args: Arguments to exclude from key generation
        include_result: Include function result in cache key
        invalidate_on: List of events that should invalidate this cache
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = _generate_cache_key(
                func, args, kwargs, key_prefix, key_generator, exclude_args, include_result
            )

            # Try to get from cache
            cached_result = await cache_service.get(cache_key)
            if cached_result is not None:
                logger.debug(f"Cache hit for {func.__name__}: {cache_key}")
                return cached_result

            # Execute function
            logger.debug(f"Cache miss for {func.__name__}: {cache_key}")
            result = await func(*args, **kwargs)

            # Cache the result
            await cache_service.set(cache_key, result, ttl_seconds, strategy)

            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = _generate_cache_key(
                func, args, kwargs, key_prefix, key_generator, exclude_args, include_result
            )

            # For sync functions, we need to run async cache operations in event loop
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            # Try to get from cache
            cached_result = loop.run_until_complete(cache_service.get(cache_key))
            if cached_result is not None:
                logger.debug(f"Cache hit for {func.__name__}: {cache_key}")
                return cached_result

            # Execute function
            logger.debug(f"Cache miss for {func.__name__}: {cache_key}")
            result = func(*args, **kwargs)

            # Cache the result
            loop.run_until_complete(cache_service.set(cache_key, result, ttl_seconds, strategy))

            return result

        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        else:
            return sync_wrapper  # type: ignore

    return decorator


def cached_query(
    cache_service: MultiLevelCache,
    ttl_minutes: int = 15,
    table_name: Optional[str] = None,
    query_hash: Optional[Callable] = None,
):
    """
    Specialized decorator for database query caching.

    Args:
        cache_service: MultiLevelCache instance
        ttl_minutes: Time-to-live in minutes
        table_name: Database table name for invalidation
        query_hash: Custom query hash function
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Generate query-specific cache key
            if query_hash:
                cache_key = f"query:{query_hash(*args, **kwargs)}"
            else:
                cache_key = f"query:{_generate_query_hash(func, args, kwargs)}"

            # Add table name if provided
            if table_name:
                cache_key = f"{table_name}:{cache_key}"

            # Try to get from cache
            cached_result = await cache_service.get(cache_key)
            if cached_result is not None:
                logger.debug(f"Query cache hit for {func.__name__}: {cache_key}")
                return cached_result

            # Execute query
            logger.debug(f"Query cache miss for {func.__name__}: {cache_key}")
            result = await func(*args, **kwargs)

            # Cache the result
            ttl_seconds = ttl_minutes * 60
            await cache_service.set(cache_key, result, ttl_seconds)

            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Generate query-specific cache key
            if query_hash:
                cache_key = f"query:{query_hash(*args, **kwargs)}"
            else:
                cache_key = f"query:{_generate_query_hash(func, args, kwargs)}"

            # Add table name if provided
            if table_name:
                cache_key = f"{table_name}:{cache_key}"

            # Handle sync execution
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            # Try to get from cache
            cached_result = loop.run_until_complete(cache_service.get(cache_key))
            if cached_result is not None:
                logger.debug(f"Query cache hit for {func.__name__}: {cache_key}")
                return cached_result

            # Execute query
            logger.debug(f"Query cache miss for {func.__name__}: {cache_key}")
            result = func(*args, **kwargs)

            # Cache the result
            ttl_seconds = ttl_minutes * 60
            loop.run_until_complete(cache_service.set(cache_key, result, ttl_seconds))

            return result

        # Return appropriate wrapper
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        else:
            return sync_wrapper  # type: ignore

    return decorator


def cached_user_data(
    cache_service: MultiLevelCache,
    ttl_hours: int = 1,
    data_type: str = "profile",
):
    """
    Specialized decorator for user data caching.

    Args:
        cache_service: MultiLevelCache instance
        ttl_hours: Time-to-live in hours
        data_type: Type of user data (profile, preferences, etc.)
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Extract user_id from arguments
            user_id = _extract_user_id(args, kwargs)
            if user_id is None:
                logger.warning(f"Could not extract user_id for {func.__name__}, skipping cache")
                return await func(*args, **kwargs)

            cache_key = f"user:{data_type}:{user_id}"

            # Try to get from cache
            cached_result = await cache_service.get(cache_key)
            if cached_result is not None:
                logger.debug(f"User data cache hit for {func.__name__}: {cache_key}")
                return cached_result

            # Execute function
            logger.debug(f"User data cache miss for {func.__name__}: {cache_key}")
            result = await func(*args, **kwargs)

            # Cache the result
            ttl_seconds = ttl_hours * 3600
            await cache_service.set(cache_key, result, ttl_seconds)

            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Extract user_id from arguments
            user_id = _extract_user_id(args, kwargs)
            if user_id is None:
                logger.warning(f"Could not extract user_id for {func.__name__}, skipping cache")
                return func(*args, **kwargs)

            cache_key = f"user:{data_type}:{user_id}"

            # Handle sync execution
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            # Try to get from cache
            cached_result = loop.run_until_complete(cache_service.get(cache_key))
            if cached_result is not None:
                logger.debug(f"User data cache hit for {func.__name__}: {cache_key}")
                return cached_result

            # Execute function
            logger.debug(f"User data cache miss for {func.__name__}: {cache_key}")
            result = func(*args, **kwargs)

            # Cache the result
            ttl_seconds = ttl_hours * 3600
            loop.run_until_complete(cache_service.set(cache_key, result, ttl_seconds))

            return result

        # Return appropriate wrapper
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        else:
            return sync_wrapper  # type: ignore

    return decorator


def cached_organization_data(
    cache_service: MultiLevelCache,
    ttl_hours: int = 2,
    data_type: str = "settings",
):
    """
    Specialized decorator for organization data caching.

    Args:
        cache_service: MultiLevelCache instance
        ttl_hours: Time-to-live in hours
        data_type: Type of organization data (settings, members, etc.)
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Extract organization_id from arguments
            org_id = _extract_organization_id(args, kwargs)
            if org_id is None:
                logger.warning(f"Could not extract organization_id for {func.__name__}, skipping cache")
                return await func(*args, **kwargs)

            cache_key = f"org:{data_type}:{org_id}"

            # Try to get from cache
            cached_result = await cache_service.get(cache_key)
            if cached_result is not None:
                logger.debug(f"Organization data cache hit for {func.__name__}: {cache_key}")
                return cached_result

            # Execute function
            logger.debug(f"Organization data cache miss for {func.__name__}: {cache_key}")
            result = await func(*args, **kwargs)

            # Cache the result
            ttl_seconds = ttl_hours * 3600
            await cache_service.set(cache_key, result, ttl_seconds)

            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Extract organization_id from arguments
            org_id = _extract_organization_id(args, kwargs)
            if org_id is None:
                logger.warning(f"Could not extract organization_id for {func.__name__}, skipping cache")
                return func(*args, **kwargs)

            cache_key = f"org:{data_type}:{org_id}"

            # Handle sync execution
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            # Try to get from cache
            cached_result = loop.run_until_complete(cache_service.get(cache_key))
            if cached_result is not None:
                logger.debug(f"Organization data cache hit for {func.__name__}: {cache_key}")
                return cached_result

            # Execute function
            logger.debug(f"Organization data cache miss for {func.__name__}: {cache_key}")
            result = func(*args, **kwargs)

            # Cache the result
            ttl_seconds = ttl_hours * 3600
            loop.run_until_complete(cache_service.set(cache_key, result, ttl_seconds))

            return result

        # Return appropriate wrapper
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        else:
            return sync_wrapper  # type: ignore

    return decorator


def invalidate_cache(
    cache_service: MultiLevelCache,
    pattern: Optional[str] = None,
    keys: Optional[List[str]] = None,
):
    """
    Decorator to invalidate cache after function execution.

    Args:
        cache_service: MultiLevelCache instance
        pattern: Pattern to match for invalidation
        keys: Specific keys to invalidate
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Execute function
            result = await func(*args, **kwargs)

            # Invalidate cache
            if pattern:
                invalidated = await cache_service.invalidate_pattern(pattern)
                logger.debug(f"Invalidated {invalidated} cache entries matching pattern: {pattern}")

            if keys:
                for key in keys:
                    await cache_service.delete(key)
                    logger.debug(f"Invalidated cache key: {key}")

            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Execute function
            result = func(*args, **kwargs)

            # Handle sync invalidation
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            # Invalidate cache
            if pattern:
                invalidated = loop.run_until_complete(cache_service.invalidate_pattern(pattern))
                logger.debug(f"Invalidated {invalidated} cache entries matching pattern: {pattern}")

            if keys:
                for key in keys:
                    loop.run_until_complete(cache_service.delete(key))
                    logger.debug(f"Invalidated cache key: {key}")

            return result

        # Return appropriate wrapper
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        else:
            return sync_wrapper  # type: ignore

    return decorator


def cache_warm(
    cache_service: MultiLevelCache,
    loader: Callable,
    ttl_seconds: int = 300,
):
    """
    Decorator to warm cache on function execution.

    Args:
        cache_service: MultiLevelCache instance
        loader: Function to load data for warming
        ttl_seconds: Time-to-live for warmed data
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Execute function
            result = await func(*args, **kwargs)

            # Warm cache in background
            asyncio.create_task(_warm_cache_background(cache_service, loader, ttl_seconds))

            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Execute function
            result = func(*args, **kwargs)

            # Warm cache in background
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            asyncio.create_task(_warm_cache_background(cache_service, loader, ttl_seconds))

            return result

        # Return appropriate wrapper
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        else:
            return sync_wrapper  # type: ignore

    return decorator


# Helper functions

def _generate_cache_key(
    func: Callable,
    args: tuple,
    kwargs: dict,
    prefix: str = "",
    key_generator: Optional[Callable] = None,
    exclude_args: Optional[List[str]] = None,
    include_result: bool = False,
) -> str:
    """Generate cache key for function."""
    if key_generator:
        return key_generator(*args, **kwargs)

    # Build key components
    key_parts = [prefix or func.__module__, func.__name__]

    # Process arguments
    exclude = exclude_args or []
    sensitive_keys = {"password", "token", "secret", "key", "auth", "credential"}

    # Handle positional arguments (skip self for methods)
    for i, arg in enumerate(args):
        if i == 0 and hasattr(arg, "__self__"):  # Skip self for methods
            continue
        key_parts.append(str(arg))

    # Handle keyword arguments
    for key, value in sorted(kwargs.items()):
        if key in exclude or key.lower() in sensitive_keys:
            key_parts.append(f"{key}=***")
        else:
            key_parts.append(f"{key}={value}")

    # Create hash of key components
    key_string = ":".join(key_parts)
    key_hash = hashlib.sha256(key_string.encode()).hexdigest()[:16]

    return f"func:{func.__module__}.{func.__name__}:{key_hash}"


def _generate_query_hash(func: Callable, args: tuple, kwargs: dict) -> str:
    """Generate hash for database query."""
    # Extract query-relevant arguments
    query_args = {}

    # Common query parameters
    query_params = ["where", "limit", "offset", "order_by", "filters"]

    for param in query_params:
        if param in kwargs:
            query_args[param] = kwargs[param]

    # Create hash
    query_string = json.dumps(query_args, sort_keys=True, default=str)
    return hashlib.sha256(query_string.encode()).hexdigest()[:16]


def _extract_user_id(args: tuple, kwargs: dict) -> Optional[int]:
    """Extract user_id from function arguments."""
    # Check kwargs first
    if "user_id" in kwargs:
        return kwargs["user_id"]
    if "id" in kwargs and "user" in kwargs["id"]:
        return kwargs["id"]

    # Check args
    for arg in args:
        if isinstance(arg, int) and arg > 0:  # Simple heuristic
            return arg

    return None


def _extract_organization_id(args: tuple, kwargs: dict) -> Optional[int]:
    """Extract organization_id from function arguments."""
    # Check kwargs first
    if "organization_id" in kwargs:
        return kwargs["organization_id"]
    if "org_id" in kwargs:
        return kwargs["org_id"]

    # Check args
    for arg in args:
        if isinstance(arg, int) and arg > 0:  # Simple heuristic
            return arg

    return None


async def _warm_cache_background(
    cache_service: MultiLevelCache,
    loader: Callable,
    ttl_seconds: int,
) -> None:
    """Warm cache in background."""
    try:
        if asyncio.iscoroutinefunction(loader):
            data = await loader()
        else:
            data = loader()

        if isinstance(data, dict):
            # Warm multiple entries
            keys = list(data.keys())
            await cache_service.warm_cache(keys, lambda k: data[k], ttl_seconds)
        elif isinstance(data, list):
            # Warm list entries
            await cache_service.warm_cache(data, loader, ttl_seconds)

        logger.info("Cache warming completed")

    except Exception as e:
        logger.error(f"Cache warming error: {e}")


# Utility functions for cache management

class CacheManager:
    """Utility class for cache management operations."""

    def __init__(self, cache_service: MultiLevelCache) -> None:
        self.cache_service = cache_service

    async def invalidate_user_cache(self, user_id: int) -> int:
        """Invalidate all cache entries for a user."""
        patterns = [
            f"user:*:{user_id}",
            f"func:*user*:{user_id}",
            f"query:*user*:{user_id}",
        ]

        total_invalidated = 0
        for pattern in patterns:
            total_invalidated += await self.cache_service.invalidate_pattern(pattern)

        logger.info(f"Invalidated {total_invalidated} cache entries for user {user_id}")
        return total_invalidated

    async def invalidate_organization_cache(self, organization_id: int) -> int:
        """Invalidate all cache entries for an organization."""
        patterns = [
            f"org:*:{organization_id}",
            f"func:*org*:{organization_id}",
            f"query:*org*:{organization_id}",
        ]

        total_invalidated = 0
        for pattern in patterns:
            total_invalidated += await self.cache_service.invalidate_pattern(pattern)

        logger.info(f"Invalidated {total_invalidated} cache entries for organization {organization_id}")
        return total_invalidated

    async def warm_user_data(self, user_id: int, loader: Callable) -> int:
        """Warm cache with user data."""
        keys = [f"user:profile:{user_id}", f"user:preferences:{user_id}"]
        return await self.cache_service.warm_cache(keys, loader)

    async def warm_organization_data(self, organization_id: int, loader: Callable) -> int:
        """Warm cache with organization data."""
        keys = [f"org:settings:{organization_id}", f"org:members:{organization_id}"]
        return await self.cache_service.warm_cache(keys, loader)
