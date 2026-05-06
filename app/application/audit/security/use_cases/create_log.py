"""Use case for creating security audit logs."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

import opentelemetry.trace as trace

from app.core.exceptions import BadRequestException
from app.domain.audit.security.entities import AuditSecurityEvent
from app.domain.audit.security.value_objects import SecurityEventType, SeverityLevel
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum

tracer = trace.get_tracer(__name__)


class CreateSecurityAuditLogUseCase:
    """Use case for creating a security audit log entry."""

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

    async def execute(self, log_data: Dict[str, Any]) -> AuditSecurityEvent:
        """Create a security audit log entry."""
        with tracer.start_as_current_span("audit_security.create_log") as span:
            # Validate required fields
            required_fields = ["event_type", "severity", "description"]
            for field in required_fields:
                if field not in log_data:
                    raise BadRequestException(f"Missing required field: {field}")

            # Validate event type
            try:
                event_type = SecurityEventType(log_data["event_type"])
            except ValueError:
                raise BadRequestException(f"Invalid event type: {log_data['event_type']}")

            # Validate severity level
            try:
                severity = SeverityLevel(log_data["severity"])
            except ValueError:
                raise BadRequestException(f"Invalid severity level: {log_data['severity']}")

            span.set_attribute("event_type", log_data["event_type"])
            span.set_attribute("severity", log_data["severity"])

            # Create security event
            security_event = AuditSecurityEvent(
                event_type=event_type,
                severity=severity,
                description=log_data["description"],
                affected_org_user_id=log_data.get("affected_org_user_id"),
                triggered_by_admin_id=log_data.get("triggered_by_admin_id"),
                organization_id=log_data.get("organization_id"),
                ip_address=log_data.get("ip_address"),
                user_agent=log_data.get("user_agent"),
                resource_id=log_data.get("resource_id"),
                resource_type=log_data.get("resource_type"),
                event_metadata=log_data.get("metadata", {}),
                occurred_at=log_data.get("timestamp", datetime.now(timezone.utc)),
            )

            async with self.unit_of_work:
                try:
                    # Save to repository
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
                            "affected_org_user_id": saved_event.affected_org_user_id,
                            "triggered_by_admin_id": saved_event.triggered_by_admin_id,
                            "organization_id": saved_event.organization_id,
                        },
                    )

                    self.logger.info(
                        f"Created security audit log: {saved_event.id}",
                        extra={
                            "event_type": saved_event.event_type.value,
                            "severity": saved_event.severity.value,
                            "affected_org_user_id": saved_event.affected_org_user_id,
                            "triggered_by_admin_id": saved_event.triggered_by_admin_id,
                            "organization_id": saved_event.organization_id,
                            "ip_address": saved_event.ip_address,
                        },
                    )

                    await self.unit_of_work.commit()
                    span.set_status(trace.Status(trace.StatusCode.OK))
                    return saved_event

                except Exception as e:
                    await self.unit_of_work.rollback()
                    span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                    self.logger.error(f"Failed to create security audit log: {str(e)}")
                    raise
