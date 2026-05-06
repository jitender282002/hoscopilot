"""Use case for cleaning up old security audit logs."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import opentelemetry.trace as trace

from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum

tracer = trace.get_tracer(__name__)


class CleanupOldSecurityAuditLogsUseCase:
    """Use case for cleaning up old security audit logs based on retention policy."""

    def __init__(
        self,
        security_audit_repository: Any,
        settings: Any,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
    ):
        self.security_audit_repository = security_audit_repository
        self.settings = settings
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger

    async def execute(self, days: int) -> int:
        """Clean up old security audit logs based on retention policy."""
        with tracer.start_as_current_span("audit_security.cleanup") as span:
            span.set_attribute("days", days)

            try:
                retention_date = datetime.now(timezone.utc) - timedelta(days=days)
                span.set_attribute("retention_date", retention_date.isoformat())

                async with self.unit_of_work:
                    deleted_count = (
                        await self.security_audit_repository.delete_older_than(
                            retention_date
                        )
                    )

                    if deleted_count > 0:
                        # Audit the cleanup
                        await self.audit_logger.log(
                            action=AuditActionEnum.DELETE,
                            target_type=AuditTargetTypeEnum.SYSTEM,
                            resource_id="batch_cleanup",
                            details={
                                "operation": "cleanup_security_logs",
                                "older_than_days": days,
                                "deleted_count": deleted_count,
                            },
                        )

                        await self.unit_of_work.commit()

                    span.set_attribute("deleted_count", deleted_count)
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    self.logger.info(
                        f"Cleaned up {deleted_count} security audit logs older than {days} days",
                        extra={
                            "days": days,
                            "deleted_count": deleted_count,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return deleted_count

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to cleanup security audit logs: {str(e)}")
                raise
