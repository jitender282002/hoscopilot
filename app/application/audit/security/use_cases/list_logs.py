"""Use case for listing security audit logs."""
from __future__ import annotations

from typing import Any, List, Optional

import opentelemetry.trace as trace

from app.domain.audit.security.entities import AuditSecurityEvent

tracer = trace.get_tracer(__name__)


class ListSecurityAuditLogsUseCase:
    """Use case for listing security audit logs with filtering and pagination."""

    def __init__(
        self,
        security_audit_repository: Any,
        logger: Any,
    ):
        self.security_audit_repository = security_audit_repository
        self.logger = logger

    async def execute(
        self,
        event_type: Optional[str] = None,
        user_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditSecurityEvent]:
        """List security audit logs with filtering and pagination."""
        with tracer.start_as_current_span("audit_security.list_logs") as span:
            span.set_attribute("limit", limit)
            span.set_attribute("offset", offset)
            if event_type:
                span.set_attribute("event_type", event_type)
            if user_id:
                span.set_attribute("user_id", user_id)

            try:
                logs = await self.security_audit_repository.list_logs(
                    event_type=event_type,
                    user_id=user_id,
                    start_date=start_date,
                    end_date=end_date,
                    limit=limit,
                    offset=offset,
                )

                span.set_attribute("result_count", len(logs))
                span.set_status(trace.Status(trace.StatusCode.OK))

                return logs

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to list security audit logs: {str(e)}")
                raise
