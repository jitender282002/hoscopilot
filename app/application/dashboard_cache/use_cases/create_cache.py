"""Use case for creating dashboard cache entries."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict

import opentelemetry.trace as trace

from app.domain.dashboard_cache.entities import DashboardCache
from app.domain.dashboard_cache.value_objects import CacheType, CacheStatus

tracer = trace.get_tracer(__name__)


class CreateDashboardCacheUseCase:
    """Use case for creating dashboard cache entries."""

    def __init__(
        self,
        dashboard_cache_repository: Any,
        cache_service: Any,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
    ):
        self.dashboard_cache_repository = dashboard_cache_repository
        self.cache_service = cache_service
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger

    async def execute(self, cache_data: Dict[str, Any]) -> DashboardCache:
        """Create a dashboard cache entry."""
        with tracer.start_as_current_span("dashboard_cache.create") as span:
            # Validate required fields
            required_fields = ["key", "cache_type", "data"]
            for field in required_fields:
                if field not in cache_data:
                    raise ValueError(f"Missing required field: {field}")

            # Validate cache type
            try:
                cache_type = CacheType(cache_data["cache_type"])
            except ValueError:
                raise ValueError(f"Invalid cache type: {cache_data['cache_type']}")

            span.set_attribute("cache_key", cache_data["key"])
            span.set_attribute("cache_type", cache_data["cache_type"])

            # Check if cache key already exists
            existing_cache = await self.dashboard_cache_repository.get_by_key(
                cache_data["key"]
            )
            if existing_cache:
                raise ValueError(f"Cache key already exists: {cache_data['key']}")

            # Calculate expiration time
            ttl = cache_data.get("ttl", 3600)  # Default 1 hour
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl)

            # Create cache entry
            cache_entry = DashboardCache(
                key=cache_data["key"],
                cache_type=cache_type,
                data=cache_data["data"],
                metadata=cache_data.get("metadata", {}),
                ttl=ttl,
                expires_at=expires_at,
                user_id=cache_data.get("user_id"),
                status=CacheStatus.ACTIVE,
            )

            async with self.unit_of_work:
                try:
                    # Save to repository
                    saved_cache = await self.dashboard_cache_repository.create(
                        cache_entry
                    )

                    # Store in Redis cache
                    await self.cache_service.set(
                        key=cache_entry.key, value=cache_entry.data, ttl=ttl
                    )


                    # Create domain event
                    from app.domain.dashboard_cache.events import event_cache_created
                    event = event_cache_created(saved_cache, actor_id=saved_cache.user_id)
                    self.unit_of_work.collect([event])

                    self.logger.info(
                        f"Created dashboard cache: {saved_cache.key}",
                        extra={
                            "cache_id": saved_cache.id,
                            "cache_key": saved_cache.key,
                            "cache_type": saved_cache.cache_type.value,
                            "ttl": saved_cache.ttl,
                        },
                    )

                    await self.unit_of_work.commit()
                    span.set_status(trace.Status(trace.StatusCode.OK))
                    return saved_cache

                except Exception as e:
                    await self.unit_of_work.rollback()
                    span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                    self.logger.error(f"Failed to create dashboard cache: {str(e)}")
                    raise
