"""Use case for tracking security events."""
from __future__ import annotations

from typing import Any, Dict

import opentelemetry.trace as trace

from app.core.exceptions import BadRequestException
from app.domain.audit.security.entities import AuditSecurityEvent
from app.domain.audit.security.value_objects import SecurityEventType, SeverityLevel
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum

tracer = trace.get_tracer(__name__)


class TrackSecurityEventUseCase:
    """Use case for tracking security events."""

    def __init__(
        self,
        security_audit_repository: Any,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
    ):
        self.security_audit_repository = security_audit_repository
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger

    async def execute(self, event_data: Dict[str, Any]) -> AuditSecurityEvent:
        """Track a security event."""
        with tracer.start_as_current_span("audit_security.track_event") as span:
            try:
                # Basic validation
                if "event_type" not in event_data:
                    raise BadRequestException("Missing event_type")

                span.set_attribute("event_type", event_data["event_type"])

                # Create event entity
                try:
                    security_event = AuditSecurityEvent(
                        event_type=SecurityEventType(event_data["event_type"]),
                        severity=SeverityLevel(event_data.get("severity", "info")),
                        description=event_data.get("description", ""),
                        user_id=event_data.get("user_id"),
                        ip_address=event_data.get("ip_address"),
                        metadata=event_data.get("metadata", {}),
                    )
                except ValueError as e:
                    raise BadRequestException(f"Invalid event data: {str(e)}")

                async with self.unit_of_work:
                    saved_event = await self.security_audit_repository.create(
                        security_event
                    )

                    # Log audit trail
                    await self.audit_logger.log(
                        action=AuditActionEnum.CREATE,
                        target_type=AuditTargetTypeEnum.SYSTEM,
                        resource_id=str(saved_event.id),
                        details={
                            "event_type": saved_event.event_type.value,
                            "severity": saved_event.severity.value,
                            "track_operation": True,
                        },
                    )

                    await self.unit_of_work.commit()

                span.set_status(trace.Status(trace.StatusCode.OK))
                self.logger.info(
                    f"Tracked security event: {saved_event.event_type.value}",
                    extra={
                        "event_id": saved_event.id,
                        "event_type": saved_event.event_type.value,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return saved_event

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to track security event: {str(e)}")
                raise
