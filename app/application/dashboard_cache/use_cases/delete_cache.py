"""Use case for deleting dashboard cache."""
from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

tracer = trace.get_tracer(__name__)


class DeleteDashboardCacheUseCase:
    """Use case for deleting a dashboard cache entry."""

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

    async def execute(self, cache_id: str) -> bool:
        """Delete a dashboard cache entry."""
        with tracer.start_as_current_span("delete_dashboard_cache") as span:
            span.set_attribute("cache_id", cache_id)

            try:
                async with self.unit_of_work:
                    # check if exists
                    cache = await self.dashboard_cache_repository.get_by_id(cache_id)
                    if not cache:
                        self.logger.warning(f"Cache entry not found: {cache_id}")
                        return False

                    await self.dashboard_cache_repository.delete(cache_id)


                    # Create domain event
                    from app.domain.dashboard_cache.events import event_cache_deleted
                    event = event_cache_deleted(cache)
                    self.unit_of_work.collect([event])
                    await self.unit_of_work.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self.logger.info(
                        f"Deleted dashboard cache: {cache_id}",
                        extra={
                            "cache_id": cache_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    return True

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to delete dashboard cache: {str(e)}")
                raise
