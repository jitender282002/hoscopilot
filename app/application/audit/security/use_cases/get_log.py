"""Use case for retrieving security audit logs."""
from __future__ import annotations

from typing import Any, Optional

import opentelemetry.trace as trace

from app.domain.audit.security.entities import AuditSecurityEvent

tracer = trace.get_tracer(__name__)


class GetSecurityAuditLogUseCase:
    """Use case for retrieving a security audit log by ID."""

    def __init__(
        self,
        security_audit_repository: Any,
        logger: Any,
    ):
        self.security_audit_repository = security_audit_repository
        self.logger = logger

    async def execute(self, log_id: str) -> Optional[AuditSecurityEvent]:
        """Retrieve a security audit log by ID."""
        with tracer.start_as_current_span("audit_security.get_log") as span:
            span.set_attribute("log_id", log_id)

            try:
                log = await self.security_audit_repository.get_by_id(log_id)

                if not log:
                    span.set_attribute("found", False)
                    self.logger.info(f"Security audit log not found: {log_id}")
                    return None

                span.set_attribute("found", True)
                span.set_status(trace.Status(trace.StatusCode.OK))

                return log

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to retrieve security audit log: {str(e)}")
                raise
