"""Use case for listing dashboard caches."""
from __future__ import annotations

from typing import Any, List, Optional

import opentelemetry.trace as trace

from app.domain.dashboard_cache.entities import DashboardCache

tracer = trace.get_tracer(__name__)


class ListDashboardCachesUseCase:
    """Use case for listing dashboard caches with filtering and pagination."""

    def __init__(
        self,
        dashboard_cache_repository: Any,
        logger: Any,
    ):
        self.dashboard_cache_repository = dashboard_cache_repository
        self.logger = logger

    async def execute(
        self, dashboard_id: Optional[str] = None, limit: int = 100, offset: int = 0
    ) -> List[DashboardCache]:
        """List dashboard caches with filtering and pagination."""
        with tracer.start_as_current_span("list_dashboard_caches") as span:
            span.set_attribute("limit", limit)
            span.set_attribute("offset", offset)
            if dashboard_id:
                span.set_attribute("dashboard_id", dashboard_id)

            try:
                caches = await self.dashboard_cache_repository.list_caches(
                    dashboard_id=dashboard_id, limit=limit, offset=offset
                )

                span.set_attribute("result_count", len(caches))
                span.set_status(trace.Status(trace.StatusCode.OK))

                return caches

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to list dashboard caches: {str(e)}")
                raise
