"""Use case for retrieving security events."""
from __future__ import annotations

from typing import Any, List, Optional

import opentelemetry.trace as trace

from app.domain.audit.security.entities import AuditSecurityEvent

tracer = trace.get_tracer(__name__)


class GetSecurityEventsUseCase:
    """Use case for retrieving security events."""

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
        severity: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditSecurityEvent]:
        """Retrieve security events."""
        with tracer.start_as_current_span("audit_security.get_events") as span:
            span.set_attribute("limit", limit)
            span.set_attribute("offset", offset)
            if event_type:
                span.set_attribute("event_type", event_type)
            if severity:
                span.set_attribute("severity", severity)

            try:
                events = await self.security_audit_repository.get_events(
                    event_type=event_type, severity=severity, limit=limit, offset=offset
                )

                span.set_attribute("result_count", len(events))
                span.set_status(trace.Status(trace.StatusCode.OK))

                return events

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to retrieve security events: {str(e)}")
                raise
