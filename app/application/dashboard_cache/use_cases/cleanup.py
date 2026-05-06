"""Use case for cleaning up expired dashboard cache."""
from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum

tracer = trace.get_tracer(__name__)


class CleanupExpiredDashboardCacheUseCase:
    """Use case for cleaning up expired dashboard cache entries."""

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

    async def execute(self) -> int:
        """Clean up expired dashboard cache entries."""
        with tracer.start_as_current_span("cleanup_expired_dashboard_cache") as span:
            try:
                async with self.unit_of_work:
                    deleted_count = (
                        await self.dashboard_cache_repository.delete_expired()
                    )

                    if deleted_count > 0:
                        # Audit log
                        await self.audit_logger.log(
                            action=AuditActionEnum.DELETE,
                            target_type=AuditTargetTypeEnum.SYSTEM,
                            resource_id="batch_cleanup",
                            details={
                                "operation": "cleanup_expired_cache",
                                "deleted_count": deleted_count,
                            },
                        )

                        await self.unit_of_work.commit()

                    span.set_attribute("deleted_count", deleted_count)
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    self.logger.info(
                        f"Cleaned up {deleted_count} expired dashboard cache entries",
                        extra={
                            "deleted_count": deleted_count,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return deleted_count

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to cleanup expired cache: {str(e)}")
                raise
