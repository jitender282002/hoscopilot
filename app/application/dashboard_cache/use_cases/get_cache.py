"""Use case for retrieving dashboard cache."""
from __future__ import annotations

from typing import Any, Optional

import opentelemetry.trace as trace

from app.domain.dashboard_cache.entities import DashboardCache

tracer = trace.get_tracer(__name__)


class GetDashboardCacheUseCase:
    """Use case for retrieving a dashboard cache by ID."""

    def __init__(
        self,
        dashboard_cache_repository: Any,
        logger: Any,
    ):
        self.dashboard_cache_repository = dashboard_cache_repository
        self.logger = logger

    async def execute(self, cache_id: str) -> Optional[DashboardCache]:
        """Retrieve a dashboard cache by ID."""
        with tracer.start_as_current_span("get_dashboard_cache") as span:
            span.set_attribute("cache_id", cache_id)

            try:
                cache = await self.dashboard_cache_repository.get_by_id(cache_id)

                if cache:
                    span.set_attribute("cache_found", True)
                    # Check expiration
                    if cache.is_expired:
                        span.set_attribute("cache_expired", True)
                        self.logger.info(f"Cache expired: {cache_id}")
                        return None
                else:
                    span.set_attribute("cache_found", False)

                span.set_status(trace.Status(trace.StatusCode.OK))
                return cache

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to retrieve dashboard cache: {str(e)}")
                raise
