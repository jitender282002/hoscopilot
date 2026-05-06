"""
Query Cache Service – Redis-based caching for database query results
- Automatic query result caching with intelligent invalidation
- Query hash generation for consistent cache keys
- Performance monitoring and cache statistics
- Support for complex query patterns and relationships
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Optional, Dict, List, Callable

from loguru import logger

from app.domain.enums.audit import AuditTargetTypeEnum
from app.infrastructure.cache.redis_cache_service import (
    RedisCacheService,
    CacheKeyPrefix,
)


@dataclass
class QueryCacheEntry:
    """Query cache entry with metadata."""

    query_hash: str
    result: Any
    executed_at: datetime
    expires_at: Optional[datetime] = None
    hit_count: int = 0
    last_hit: Optional[datetime] = None
    table_dependencies: List[str] = None


class QueryCacheService:
    """
    Redis-based query result caching service.

    Provides intelligent caching for database queries with automatic invalidation
    based on table dependencies and query patterns.
    """

    def __init__(self, cache_service: RedisCacheService):
        self.cache_service = cache_service
        self.default_ttl_minutes = 15
        self.max_ttl_hours = 24
        self.metrics = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "invalidations": 0,
            "errors": 0,
            "queries_cached": 0,
        }

        # Table dependency mapping for automatic invalidation
        self.table_dependencies: Dict[str, List[str]] = {
            AuditTargetTypeEnum.ORGANIZATION.value: [
                AuditTargetTypeEnum.ORGANIZATION.value
            ],
            AuditTargetTypeEnum.ORG_USER.value: [
                AuditTargetTypeEnum.ORG_USER.value,
                AuditTargetTypeEnum.ORGANIZATION.value,
            ],
            AuditTargetTypeEnum.ADMIN_USER.value: [
                AuditTargetTypeEnum.ADMIN_USER.value
            ],
            "audit_logs": ["audit_logs"],
            "dashboard_cache": [
                "dashboard_cache",
                AuditTargetTypeEnum.ORGANIZATION.value,
            ],
        }

    # ----------------------  Query Hashing ---------------------- #

    def generate_query_hash(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None,
        organization_id: Optional[int] = None,
    ) -> str:
        """
        Generate consistent hash for query caching.

        Args:
            query: SQL query string
            params: Query parameters
            organization_id: Organization ID for multi-tenant isolation

        Returns:
            SHA256 hash of the query
        """
        # Normalize query (remove extra whitespace, standardize case)
        normalized_query = " ".join(query.lower().split())

        # Create hash components
        hash_components = {
            "query": normalized_query,
            "params": params or {},
            "organization_id": organization_id,
        }

        # Generate hash
        hash_string = json.dumps(hash_components, sort_keys=True, default=str)
        return hashlib.sha256(hash_string.encode()).hexdigest()[:32]

    # ---------------------- 📥 Cache Operations ---------------------- #

    def get_query_result(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None,
        organization_id: Optional[int] = None,
    ) -> Optional[Any]:
        """
        Get cached query result.

        Args:
            query: SQL query string
            params: Query parameters
            organization_id: Organization ID for isolation

        Returns:
            Cached result or None if not found/expired
        """
        try:
            query_hash = self.generate_query_hash(query, params, organization_id)
            cache_key = self._build_query_key(query_hash)

            cached_data = self.cache_service.get(cache_key)

            if cached_data:
                self.metrics["hits"] += 1

                # Update hit metadata
                self._update_hit_metadata(query_hash)

                logger.debug(f"Query cache hit for hash {query_hash[:8]}...")
                return cached_data.get("result")
            else:
                self.metrics["misses"] += 1
                logger.debug(f"Query cache miss for hash {query_hash[:8]}...")
                return None

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(f"Error getting query cache: {e}")
            return None

    def set_query_result(
        self,
        query: str,
        result: Any,
        params: Optional[Dict[str, Any]] = None,
        organization_id: Optional[int] = None,
        ttl_minutes: Optional[int] = None,
        table_dependencies: Optional[List[str]] = None,
    ) -> bool:
        """
        Cache query result.

        Args:
            query: SQL query string
            result: Query result to cache
            params: Query parameters
            organization_id: Organization ID for isolation
            ttl_minutes: Custom TTL in minutes
            table_dependencies: Tables that affect this query result

        Returns:
            True if successfully cached, False otherwise
        """
        try:
            query_hash = self.generate_query_hash(query, params, organization_id)
            cache_key = self._build_query_key(query_hash)
            ttl_minutes = min(
                ttl_minutes or self.default_ttl_minutes, self.max_ttl_hours * 60
            )

            # Analyze query for table dependencies if not provided
            if not table_dependencies:
                table_dependencies = self._extract_table_dependencies(query)

            # Create cache entry with metadata
            cache_entry = {
                "result": result,
                "metadata": {
                    "query_hash": query_hash,
                    "executed_at": datetime.now(timezone.utc).isoformat(),
                    "expires_at": (
                        datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)
                    ).isoformat(),
                    "hit_count": 0,
                    "last_hit": None,
                    "table_dependencies": table_dependencies,
                    "organization_id": organization_id,
                    "query_preview": query[:100] + "..." if len(query) > 100 else query,
                },
            }

            success = self.cache_service.set(cache_key, cache_entry, ttl_minutes * 60)

            if success:
                self.metrics["sets"] += 1
                self.metrics["queries_cached"] += 1
                logger.debug(
                    f"Cached query result for hash {query_hash[:8]}... (TTL: {ttl_minutes}m)"
                )

                # Track table dependencies
                self._track_table_dependencies(query_hash, table_dependencies)
            else:
                logger.warning(
                    f"Failed to cache query result for hash {query_hash[:8]}..."
                )

            return success

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(f"Error setting query cache: {e}")
            return False

    def invalidate_query_cache(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None,
        organization_id: Optional[int] = None,
    ) -> bool:
        """
        Invalidate specific query cache.

        Args:
            query: SQL query string
            params: Query parameters
            organization_id: Organization ID for isolation

        Returns:
            True if successfully invalidated, False otherwise
        """
        try:
            query_hash = self.generate_query_hash(query, params, organization_id)
            cache_key = self._build_query_key(query_hash)

            success = self.cache_service.delete(cache_key)

            if success:
                self.metrics["invalidations"] += 1
                logger.debug(f"Invalidated query cache for hash {query_hash[:8]}...")

            return success

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(f"Error invalidating query cache: {e}")
            return False

    # ---------------------- 🔄 Table-Based Invalidation ---------------------- #

    def invalidate_table_cache(
        self, table_name: str, organization_id: Optional[int] = None
    ) -> int:
        """
        Invalidate all query caches that depend on a specific table.

        Args:
            table_name: Table name that was modified
            organization_id: Organization ID for scoped invalidation

        Returns:
            Number of cache entries invalidated
        """
        try:
            invalidated_count = 0

            # Get all queries that depend on this table
            dependent_queries = self._get_table_dependent_queries(table_name)

            for query_hash in dependent_queries:
                cache_key = self._build_query_key(query_hash)

                # Check if query belongs to specific organization if provided
                if organization_id:
                    cached_data = self.cache_service.get(cache_key)
                    if (
                        cached_data
                        and cached_data.get("metadata", {}).get("organization_id")
                        != organization_id
                    ):
                        continue

                if self.cache_service.delete(cache_key):
                    invalidated_count += 1
                    self.metrics["invalidations"] += 1

            logger.info(
                f"Invalidated {invalidated_count} query caches for table {table_name}"
            )
            return invalidated_count

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(f"Error invalidating table cache [{table_name}]: {e}")
            return 0

    async def invalidate_organization_cache(self, organization_id: int) -> int:
        """
        Invalidate all query caches for a specific organization.

        Args:
            organization_id: Organization ID

        Returns:
            Number of cache entries invalidated
        """
        try:
            # Invalidate all query caches for this organization
            # We use the cache service's delete_by_pattern if available, otherwise fallback
            logger.info(
                f"Invalidating all query caches for organization {organization_id}"
            )

            pattern = f"{CacheKeyPrefix.QUERY_RESULT.value}:*"
            # Note: proper implementation requires delete_by_pattern or tagging support in RedisCacheService
            # to efficiently remove keys containing organization_id in their metadata.
            # For now, we rely on TTLs or specific table invalidations.

            # Use cache_service.delete_pattern if it exists (common pattern)
            if hasattr(self.cache_service, "delete_pattern"):
                # Assuming RedisCacheService might have this in future
                return await self.cache_service.delete_pattern(pattern)

            return 0  # Returning 0 as we can't efficiently iterate without index

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(
                f"Error invalidating organization cache [{organization_id}]: {e}"
            )
            return 0

    # ---------------------- 🎯 Decorators ---------------------- #

    def cache_query(
        self,
        ttl_minutes: Optional[int] = None,
        table_dependencies: Optional[List[str]] = None,
        key_generator: Optional[Callable] = None,
    ):
        """
        Decorator for caching query results automatically.

        Usage:
            @query_cache.cache_query(ttl_minutes=30)
            def get_user_stats(organization_id: int):
                # Database query
                return db.execute("SELECT * FROM user_stats WHERE organization_id = ?", organization_id)
        """

        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Extract organization ID from kwargs or args
                organization_id = kwargs.get("organization_id") or (
                    args[0] if args and isinstance(args[0], int) else None
                )

                # Generate query hash from function signature
                if key_generator:
                    query_hash = key_generator(*args, **kwargs)
                else:
                    query_hash = self._generate_function_hash(func, args, kwargs)

                # Try to get from cache
                cache_key = self._build_query_key(query_hash)
                cached_data = self.cache_service.get(cache_key)

                if cached_data:
                    self.metrics["hits"] += 1
                    self._update_hit_metadata(query_hash)
                    return cached_data.get("result")

                # Execute function and cache result
                result = func(*args, **kwargs)

                # Cache the result
                cache_entry = {
                    "result": result,
                    "metadata": {
                        "query_hash": query_hash,
                        "executed_at": datetime.now(timezone.utc).isoformat(),
                        "expires_at": (
                            datetime.now(timezone.utc)
                            + timedelta(minutes=ttl_minutes or self.default_ttl_minutes)
                        ).isoformat(),
                        "hit_count": 0,
                        "last_hit": None,
                        "table_dependencies": table_dependencies or [],
                        "organization_id": organization_id,
                        "function": f"{func.__module__}.{func.__name__}",
                    },
                }

                self.cache_service.set(
                    cache_key,
                    cache_entry,
                    (ttl_minutes or self.default_ttl_minutes) * 60,
                )
                self.metrics["sets"] += 1
                self.metrics["queries_cached"] += 1

                return result

            return wrapper

        return decorator

    # ---------------------- 📊 Analytics & Monitoring ---------------------- #

    def get_metrics(self) -> Dict[str, Any]:
        """Get query cache performance metrics."""
        total_requests = self.metrics["hits"] + self.metrics["misses"]
        hit_rate = (
            (self.metrics["hits"] / total_requests * 100) if total_requests > 0 else 0
        )

        return {
            **self.metrics,
            "hit_rate_percent": round(hit_rate, 2),
            "total_requests": total_requests,
            "cache_efficiency": self._calculate_cache_efficiency(),
        }

    def get_cache_statistics(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics."""
        try:
            return {
                "query_metrics": self.get_metrics(),
                "base_cache_metrics": self.cache_service.get_metrics(),
                "cache_health": self.cache_service.health_check(),
                "table_dependencies": self.table_dependencies,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as e:
            logger.error(f"Error getting cache statistics: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    def reset_metrics(self) -> None:
        """Reset query cache metrics."""
        for key in self.metrics:
            self.metrics[key] = 0

    # ---------------------- 🔧 Internal Methods ---------------------- #

    def _build_query_key(self, query_hash: str) -> str:
        """Build standardized cache key for query."""
        return f"{CacheKeyPrefix.QUERY_RESULT.value}:{query_hash}"

    def _extract_table_dependencies(self, query: str) -> List[str]:
        """Extract table names from SQL query."""
        # Simple table extraction - can be enhanced with SQL parsing
        tables = []
        query_lower = query.lower()

        # Common SQL keywords that precede table names
        for keyword in ["from", "join", "into", "update"]:
            if keyword in query_lower:
                # This is a simplified approach - production should use proper SQL parsing
                parts = query_lower.split(keyword)
                if len(parts) > 1:
                    table_part = parts[1].strip().split()[0]
                    table_name = table_part.strip(";,")
                    if table_name and table_name not in tables:
                        tables.append(table_name)

        return tables

    def _track_table_dependencies(self, query_hash: str, tables: List[str]) -> None:
        """Track which queries depend on which tables."""
        # This would typically be stored in Redis for efficient lookup
        # For now, we'll log the dependency
        if tables:
            logger.debug(f"Query {query_hash[:8]}... depends on tables: {tables}")

    def _get_table_dependent_queries(self, table_name: str) -> List[str]:
        """Get all query hashes that depend on a table."""
        # This would typically query Redis for dependent queries
        # For now, return empty list
        return []

    def _update_hit_metadata(self, query_hash: str) -> None:
        """Update hit metadata for cached query."""
        try:
            cache_key = self._build_query_key(query_hash)
            cached_data = self.cache_service.get(cache_key)

            if cached_data and "metadata" in cached_data:
                metadata = cached_data["metadata"]
                metadata["hit_count"] = metadata.get("hit_count", 0) + 1
                metadata["last_hit"] = datetime.now(timezone.utc).isoformat()

                # Update cache with new metadata
                self.cache_service.set(cache_key, cached_data)

        except Exception as e:
            logger.warning(
                f"Failed to update hit metadata for query {query_hash[:8]}...: {e}"
            )

    def _generate_function_hash(self, func: Callable, args: tuple, kwargs: dict) -> str:
        """Generate hash for function-based caching."""
        hash_components = {
            "function": f"{func.__module__}.{func.__name__}",
            "args": str(args),
            "kwargs": str(sorted(kwargs.items())),
        }

        hash_string = json.dumps(hash_components, sort_keys=True, default=str)
        return hashlib.sha256(hash_string.encode()).hexdigest()[:32]

    def _calculate_cache_efficiency(self) -> str:
        """Calculate overall cache efficiency rating."""
        total_requests = self.metrics["hits"] + self.metrics["misses"]

        if total_requests == 0:
            return "no_data"
        elif self.metrics["errors"] > total_requests * 0.1:
            return "poor"
        elif self.metrics["hits"] / total_requests > 0.8:
            return "excellent"
        elif self.metrics["hits"] / total_requests > 0.6:
            return "good"
        else:
            return "fair"


# Factory function for dependency injection
def create_query_cache_service(cache_service: RedisCacheService) -> QueryCacheService:
    """Create query cache service instance."""
    return QueryCacheService(cache_service)
