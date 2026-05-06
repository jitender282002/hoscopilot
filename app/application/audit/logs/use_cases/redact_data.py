"""Use case for redacting sensitive data from audit logs."""
from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.domain.audit.logs.entities import AuditLog
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum

tracer = trace.get_tracer(__name__)


class RedactSensitiveDataUseCase:
    """Use case for redacting sensitive data from audit logs."""

    def __init__(
        self,
        audit_log_repository: Any,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
    ):
        self.audit_log_repository = audit_log_repository
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger

    async def execute(
        self, log_id: str, fields_to_redact: List[str]
    ) -> Optional[AuditLog]:
        """Redact sensitive data from audit log."""
        with tracer.start_as_current_span("audit_logs.redact_data") as span:
            span.set_attribute("log_id", log_id)
            span.set_attribute("fields_to_redact", fields_to_redact)

            try:
                async with self.unit_of_work:
                    log_entry = await self.audit_log_repository.get_by_id(log_id)

                    if not log_entry:
                        self.logger.warning(
                            f"Audit log entry not found for redaction: {log_id}"
                        )
                        span.set_attribute("found", False)
                        return None

                    # Store original state hash or identifier if needed for verifycation

                    # Perform redaction on details
                    if log_entry.details:
                        details_copy = log_entry.details.copy()
                        for field in fields_to_redact:
                            if field in details_copy:
                                details_copy[field] = "[REDACTED]"
                        log_entry.details = details_copy

                    # Save updates
                    updated_log = await self.audit_log_repository.update(log_entry)

                    # Audit the redaction event
                    await self.audit_logger.log(
                        action=AuditActionEnum.UPDATE,
                        target_type=AuditTargetTypeEnum.SYSTEM,
                        resource_id=log_id,
                        details={
                            "operation": "redact_sensitive_data",
                            "redacted_fields": fields_to_redact,
                            "reason": "compliance_request",
                        },
                    )

                    await self.unit_of_work.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self.logger.info(
                        f"Redacted sensitive data from audit log: {log_id}",
                        extra={
                            "log_id": log_id,
                            "redacted_fields": fields_to_redact,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return updated_log

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to redact audit log data: {str(e)}")
                raise
