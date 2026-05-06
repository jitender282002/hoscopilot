"""
Dashboard Cache Service – Redis-based caching for dashboard data
- Replaces database-based dashboard cache with Redis
- Organization-specific widget caching
- Automatic cache invalidation on data changes
- Performance monitoring and metrics
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any

from loguru import logger

from app.infrastructure.cache.redis_cache_service import (
    RedisCacheService,
    CacheKeyPrefix,
)


@dataclass
class DashboardCacheEntry:
    """Dashboard cache entry with metadata."""

    organization_id: int
    widget_key: str
    data: Dict[str, Any]
    refreshed_at: datetime
    expires_at: Optional[datetime] = None
    access_count: int = 0
    last_accessed: Optional[datetime] = None


class DashboardCacheService:
    """
    Redis-based dashboard caching service.

    Provides high-performance caching for dashboard widgets and analytics data
    with organization-specific isolation and automatic invalidation.
    """

    def __init__(self, cache_service: RedisCacheService):
        self.cache_service = cache_service
        self.default_ttl_hours = 1
        self.metrics = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "invalidations": 0,
            "errors": 0,
        }

    # ---------------------- 📊 Cache Operations ---------------------- #

    def get_widget_data(
        self, organization_id: int, widget_key: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get cached widget data for organization.

        Args:
            organization_id: Organization identifier
            widget_key: Widget type/key (e.g., 'user_stats', 'revenue_chart')

        Returns:
            Cached widget data or None if not found/expired
        """
        try:
            cache_key = self._build_widget_key(organization_id, widget_key)
            cached_data = self.cache_service.get(cache_key)

            if cached_data:
                self.metrics["hits"] += 1
                logger.debug(
                    f"Cache hit for widget {widget_key} in org {organization_id}"
                )

                # Update access metadata
                self._update_access_metadata(organization_id, widget_key)
                return cached_data.get("data")
            else:
                self.metrics["misses"] += 1
                logger.debug(
                    f"Cache miss for widget {widget_key} in org {organization_id}"
                )
                return None

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(
                f"Error getting widget cache [{organization_id}:{widget_key}]: {e}"
            )
            return None

    def set_widget_data(
        self,
        organization_id: int,
        widget_key: str,
        data: Dict[str, Any],
        ttl_hours: Optional[int] = None,
    ) -> bool:
        """
        Cache widget data for organization.

        Args:
            organization_id: Organization identifier
            widget_key: Widget type/key
            data: Widget data to cache
            ttl_hours: Custom TTL in hours (overrides default)

        Returns:
            True if successfully cached, False otherwise
        """
        try:
            cache_key = self._build_widget_key(organization_id, widget_key)
            ttl_hours = ttl_hours or self.default_ttl_hours

            # Create cache entry with metadata
            cache_entry = {
                "data": data,
                "metadata": {
                    "organization_id": organization_id,
                    "widget_key": widget_key,
                    "refreshed_at": datetime.now(timezone.utc).isoformat(),
                    "expires_at": (
                        datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
                    ).isoformat(),
                    "access_count": 0,
                    "last_accessed": None,
                },
            }

            success = self.cache_service.set(cache_key, cache_entry, ttl_hours * 3600)

            if success:
                self.metrics["sets"] += 1
                logger.debug(
                    f"Cached widget {widget_key} for org {organization_id} (TTL: {ttl_hours}h)"
                )
            else:
                logger.warning(
                    f"Failed to cache widget {widget_key} for org {organization_id}"
                )

            return success

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(
                f"Error setting widget cache [{organization_id}:{widget_key}]: {e}"
            )
            return False

    def invalidate_widget(self, organization_id: int, widget_key: str) -> bool:
        """
        Invalidate specific widget cache for organization.

        Args:
            organization_id: Organization identifier
            widget_key: Widget type/key to invalidate

        Returns:
            True if successfully invalidated, False otherwise
        """
        try:
            cache_key = self._build_widget_key(organization_id, widget_key)
            success = self.cache_service.delete(cache_key)

            if success:
                self.metrics["invalidations"] += 1
                logger.debug(
                    f"Invalidated widget {widget_key} cache for org {organization_id}"
                )

            return success

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(
                f"Error invalidating widget cache [{organization_id}:{widget_key}]: {e}"
            )
            return False

    def invalidate_organization_cache(self, organization_id: int) -> int:
        """
        Invalidate all widget caches for an organization.

        Args:
            organization_id: Organization identifier

        Returns:
            Number of cache entries invalidated
        """
        try:
            # This would require pattern matching in Redis
            # For now, we'll track known widgets and invalidate them
            invalidated_count = 0

            # Common widget types that might be cached
            common_widgets = [
                "user_stats",
                "revenue_chart",
                "activity_feed",
                "performance_metrics",
                "health_status",
                "recent_events",
            ]

            for widget_key in common_widgets:
                if self.invalidate_widget(organization_id, widget_key):
                    invalidated_count += 1

            logger.info(
                f"Invalidated {invalidated_count} widget caches for org {organization_id}"
            )
            return invalidated_count

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(f"Error invalidating org cache [{organization_id}]: {e}")
            return 0

    # ---------------------- 🎯 Advanced Operations ---------------------- #

    def get_organization_cache_summary(self, organization_id: int) -> Dict[str, Any]:
        """
        Get cache summary for organization.

        Args:
            organization_id: Organization identifier

        Returns:
            Cache summary with statistics and status
        """
        try:
            summary = {
                "organization_id": organization_id,
                "cached_widgets": [],
                "total_cached": 0,
                "cache_health": "unknown",
            }

            # Check common widgets
            common_widgets = [
                "user_stats",
                "revenue_chart",
                "activity_feed",
                "performance_metrics",
                "health_status",
                "recent_events",
            ]

            for widget_key in common_widgets:
                cache_key = self._build_widget_key(organization_id, widget_key)
                cached_data = self.cache_service.get(cache_key)

                if cached_data:
                    metadata = cached_data.get("metadata", {})
                    summary["cached_widgets"].append(
                        {
                            "widget_key": widget_key,
                            "refreshed_at": metadata.get("refreshed_at"),
                            "expires_at": metadata.get("expires_at"),
                            "access_count": metadata.get("access_count", 0),
                            "last_accessed": metadata.get("last_accessed"),
                            "ttl_seconds": self.cache_service.ttl(cache_key),
                        }
                    )
                    summary["total_cached"] += 1

            # Determine cache health
            if summary["total_cached"] == 0:
                summary["cache_health"] = "empty"
            elif summary["total_cached"] >= len(common_widgets) // 2:
                summary["cache_health"] = "good"
            else:
                summary["cache_health"] = "partial"

            return summary

        except Exception as e:
            logger.error(f"Error getting cache summary for org {organization_id}: {e}")
            return {
                "organization_id": organization_id,
                "error": str(e),
                "cache_health": "error",
            }

    def warm_cache_for_organization(
        self, organization_id: int, widget_generators: Dict[str, callable]
    ) -> Dict[str, bool]:
        """
        Warm up cache for organization with pre-generated data.

        Args:
            organization_id: Organization identifier
            widget_generators: Dict of widget_key -> function that generates widget data

        Returns:
            Dict of widget_key -> success status
        """
        results = {}

        for widget_key, generator in widget_generators.items():
            try:
                logger.info(
                    f"Warming cache for widget {widget_key} in org {organization_id}"
                )

                # Generate widget data
                widget_data = generator(organization_id)

                # Cache the data
                success = self.set_widget_data(organization_id, widget_key, widget_data)
                results[widget_key] = success

                if success:
                    logger.debug(f"Successfully warmed cache for widget {widget_key}")
                else:
                    logger.warning(f"Failed to warm cache for widget {widget_key}")

            except Exception as e:
                logger.error(f"Error warming cache for widget {widget_key}: {e}")
                results[widget_key] = False

        return results

    # ---------------------- 📈 Analytics & Monitoring ---------------------- #

    def get_metrics(self) -> Dict[str, Any]:
        """Get dashboard cache performance metrics."""
        total_requests = self.metrics["hits"] + self.metrics["misses"]
        hit_rate = (
            (self.metrics["hits"] / total_requests * 100) if total_requests > 0 else 0
        )

        return {
            **self.metrics,
            "hit_rate_percent": round(hit_rate, 2),
            "total_requests": total_requests,
            "cache_health": self._get_overall_health(),
        }

    def reset_metrics(self) -> None:
        """Reset dashboard cache metrics."""
        for key in self.metrics:
            self.metrics[key] = 0

    # ---------------------- 🔧 Internal Methods ---------------------- #

    def _build_widget_key(self, organization_id: int, widget_key: str) -> str:
        """Build standardized cache key for widget."""
        return (
            f"{CacheKeyPrefix.DASHBOARD.value}:widgets:{organization_id}:{widget_key}"
        )

    def _update_access_metadata(self, organization_id: int, widget_key: str) -> None:
        """Update access metadata for cached widget."""
        try:
            cache_key = self._build_widget_key(organization_id, widget_key)
            cached_data = self.cache_service.get(cache_key)

            if cached_data and "metadata" in cached_data:
                metadata = cached_data["metadata"]
                metadata["access_count"] = metadata.get("access_count", 0) + 1
                metadata["last_accessed"] = datetime.now(timezone.utc).isoformat()

                # Update cache with new metadata
                self.cache_service.set(cache_key, cached_data)

        except Exception as e:
            logger.warning(
                f"Failed to update access metadata for widget {widget_key}: {e}"
            )

    def _get_overall_health(self) -> str:
        """Get overall cache health status."""
        total_requests = self.metrics["hits"] + self.metrics["misses"]

        if total_requests == 0:
            return "no_traffic"
        elif self.metrics["errors"] > total_requests * 0.1:  # >10% error rate
            return "unhealthy"
        elif self.metrics["hits"] / total_requests > 0.7:  # >70% hit rate
            return "excellent"
        elif self.metrics["hits"] / total_requests > 0.5:  # >50% hit rate
            return "good"
        else:
            return "poor"

    # ---------------------- 🧹 Cache Management ---------------------- #

    def cleanup_expired_cache(self) -> int:
        """Clean up expired cache entries (handled automatically by Redis TTL)."""
        # Redis handles TTL expiration automatically
        # This method is for any additional cleanup logic
        logger.info("Redis TTL handles automatic cache expiration")
        return 0

    def get_cache_statistics(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics."""
        try:
            # Get base cache service metrics
            base_metrics = self.cache_service.get_metrics()

            # Add dashboard-specific metrics
            dashboard_metrics = self.get_metrics()

            return {
                "base_cache_metrics": base_metrics,
                "dashboard_cache_metrics": dashboard_metrics,
                "cache_service_health": self.cache_service.health_check(),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        except Exception as e:
            logger.error(f"Error getting cache statistics: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }


# Factory function for dependency injection
def create_dashboard_cache_service(
    cache_service: RedisCacheService,
) -> DashboardCacheService:
    """Create dashboard cache service instance."""
    return DashboardCacheService(cache_service)
