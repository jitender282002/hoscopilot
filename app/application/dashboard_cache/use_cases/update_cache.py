"""Use case for updating dashboard cache."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

import opentelemetry.trace as trace

from app.domain.dashboard_cache.entities import DashboardCache

tracer = trace.get_tracer(__name__)


class UpdateDashboardCacheUseCase:
    """Use case for updating a dashboard cache entry."""

    def __init__(
        self,
        dashboard_cache_repository: Any,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
    ):
        self.dashboard_cache_repository = dashboard_cache_repository
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger

    async def execute(
        self, cache_id: str, update_data: Dict[str, Any]
    ) -> Optional[DashboardCache]:
        """Update a dashboard cache entry."""
        with tracer.start_as_current_span("update_dashboard_cache") as span:
            span.set_attribute("cache_id", cache_id)

            try:
                async with self.unit_of_work:
                    cache = await self.dashboard_cache_repository.get_by_id(cache_id)
                    if not cache:
                        self.logger.warning(
                            f"Cache entry not found for update: {cache_id}"
                        )
                        return None

                    # Update fields
                    for key, value in update_data.items():
                        if hasattr(cache, key):
                            setattr(cache, key, value)

                    cache.updated_at = datetime.now(timezone.utc)

                    updated_cache = await self.dashboard_cache_repository.update(cache)


                    # Create domain event
                    from app.domain.dashboard_cache.events import event_cache_updated
                    event = event_cache_updated(updated_cache, actor_id=updated_cache.user_id)
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self.logger.info(
                        f"Updated dashboard cache: {cache_id}",
                        extra={
                            "cache_id": cache_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return updated_cache

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to update dashboard cache: {str(e)}")
                raise
