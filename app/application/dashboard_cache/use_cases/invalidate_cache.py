"""Use case for invalidating dashboard cache by pattern."""
from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

tracer = trace.get_tracer(__name__)


class InvalidateDashboardCacheByPatternUseCase:
    """Use case for invalidating dashboard cache entries by pattern."""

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

    async def execute(self, pattern: str) -> int:
        """Invalidate dashboard cache entries by pattern."""
        with tracer.start_as_current_span("invalidate_dashboard_cache") as span:
            span.set_attribute("pattern", pattern)

            try:
                async with self.unit_of_work:
                    invalidated_count = (
                        await self.dashboard_cache_repository.invalidate_by_pattern(
                            pattern
                        )
                    )

                    # Create domain event
                    # Create domain event
                    from app.domain.dashboard_cache.events import event_cache_invalidated
                    event = event_cache_invalidated(pattern=pattern, count=invalidated_count)
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                    span.set_attribute("invalidated_count", invalidated_count)
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    self.logger.info(
                        f"Invalidated {invalidated_count} caches for pattern: {pattern}",
                        extra={
                            "pattern": pattern,
                            "invalidated_count": invalidated_count,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    return invalidated_count

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to invalidate cache: {str(e)}")
                raise
