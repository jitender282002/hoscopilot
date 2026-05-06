"""Use case for retrieving audit logs with comprehensive observability."""
from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

import opentelemetry.trace as trace
from opentelemetry.trace.status import Status, StatusCode
from pydantic import BaseModel, Field, field_validator

from app.domain.audit.logs.entities import AuditLog
from app.domain.audit.logs.exceptions import (
    AuditLogNotFoundError,
    AuditLogAccessDeniedError,
)


class GetAuditLogDTO(BaseModel):
    """Data transfer object for retrieving audit logs."""

    log_id: str = Field(..., description="ID of the audit log to retrieve")
    actor_id: Optional[str] = Field(
        None, description="ID of the user making the request"
    )

    @field_validator("log_id")
    @classmethod
    def validate_log_id(cls, v):
        """Validate that log_id is a valid UUID."""
        try:
            return str(UUID(v))
        except ValueError as e:
            raise ValueError(f"Invalid log ID format: {v}") from e


class GetAuditLogByIdUseCase:
    """
    Use case for retrieving an audit log by ID with comprehensive observability.

    Handles:
    - Input validation
    - Authorization checks
    - Error handling
    - Tracing and logging
    - Performance monitoring
    """

    def __init__(
        self,
        audit_log_repository: Any,
        logger: Any,
        tracer: Any,
        metrics_client: Any = None,
    ):
        self.audit_log_repository = audit_log_repository
        self.logger = logger
        self.tracer = tracer
        self.metrics_client = metrics_client

    async def execute(
        self,
        log_id: str,
        actor_id: Optional[str] = None,
    ) -> Optional[AuditLog]:
        """
        Retrieve an audit log by ID with comprehensive observability.

        Args:
            log_id: ID of the audit log to retrieve
            actor_id: Optional ID of the user making the request

        Returns:
            Optional[AuditLog]: The requested audit log if found and accessible

        Raises:
            AuditLogNotFoundError: If the audit log is not found
            AuditLogAccessDeniedError: If the user doesn't have permission to view the log
            ValueError: If the input validation fails
        """
        with self.tracer.start_as_current_span("audit_logs.get_by_id") as span:
            try:
                # 1. Validate and parse input
                get_dto = self._validate_and_parse_input(log_id, actor_id, span)

                # 2. Retrieve audit log
                audit_log = await self._retrieve_audit_log(get_dto, span)

                # 3. Record success metrics
                self._record_metrics("success")

                return audit_log

            except (AuditLogNotFoundError, AuditLogAccessDeniedError) as e:
                self._handle_expected_error(e, log_id, actor_id, span)
                raise
            except Exception as e:
                self._handle_unexpected_error(e, log_id, actor_id, span)
                raise

    def _validate_and_parse_input(
        self, log_id: str, actor_id: Optional[str], span: trace.Span
    ) -> GetAuditLogDTO:
        """Validate and parse input data."""
        try:
            # Add input data to span for debugging
            span.set_attributes(
                {
                    "audit_log.log_id": log_id,
                    "audit_log.actor_id": actor_id or "system",
                }
            )

            # Validate and parse input
            get_dto = GetAuditLogDTO(log_id=log_id, actor_id=actor_id)

            return get_dto

        except Exception as e:
            error_msg = f"Invalid audit log request: {str(e)}"
            span.record_exception(e)
            span.set_status(Status(StatusCode.ERROR, error_msg))
            self.logger.warning(
                "Audit log request validation failed",
                extra={
                    "error": str(e),
                    "log_id": log_id,
                    "actor_id": actor_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )
            raise ValueError(error_msg) from e

    async def _retrieve_audit_log(
        self, get_dto: GetAuditLogDTO, span: trace.Span
    ) -> AuditLog:
        """Retrieve and validate audit log access."""
        try:
            self.logger.info(
                "Retrieving audit log",
                extra={
                    "log_id": get_dto.log_id,
                    "actor_id": get_dto.actor_id or "system",
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            # Retrieve audit log
            audit_log = await self.audit_log_repository.get_by_id(get_dto.log_id)

            if not audit_log:
                raise AuditLogNotFoundError(f"Audit log not found: {get_dto.log_id}")

            # Check access permissions (example implementation)
            self._check_access(audit_log, get_dto.actor_id)

            # Log successful retrieval
            self.logger.info(
                "Successfully retrieved audit log",
                extra={
                    "log_id": audit_log.id,
                    "action": audit_log.action,
                    "target_type": audit_log.target_type,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            span.set_status(Status(StatusCode.OK, "Audit log retrieved successfully"))
            return audit_log

        except (AuditLogNotFoundError, AuditLogAccessDeniedError):
            # Re-raise these as they're handled in the main execute method
            raise

        except Exception as e:
            span.record_exception(e)
            span.set_status(
                Status(StatusCode.ERROR, f"Failed to retrieve audit log: {str(e)}")
            )
            self.logger.error(
                "Failed to retrieve audit log",
                extra={
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "log_id": get_dto.log_id,
                    "trace_id": span.get_span_context().trace_id,
                },
                exc_info=True,
            )
            raise

    def _check_access(self, audit_log: AuditLog, actor_id: Optional[str]) -> None:
        """Check if the actor has permission to access the audit log."""
        # Example implementation - customize based on your access control requirements
        if (
            actor_id
            and hasattr(audit_log, "actor_id")
            and audit_log.actor_id != actor_id
        ):
            # In a real implementation, you might check specific permissions here
            raise AuditLogAccessDeniedError(
                f"Actor {actor_id} is not authorized to access audit log {audit_log.id}"
            )

    def _record_metrics(self, status: str) -> None:
        """Record metrics for audit log retrieval."""
        if not hasattr(self, "metrics_client") or not self.metrics_client:
            return

        try:
            self.metrics_client.increment(
                "audit_log.retrieved",
                tags={"status": status},
            )
        except Exception as e:
            self.logger.warning(
                "Failed to record metrics",
                extra={"error": str(e)},
            )

    def _handle_expected_error(
        self, error: Exception, log_id: str, actor_id: Optional[str], span: trace.Span
    ) -> None:
        """Handle expected errors (not found, access denied)."""
        span.record_exception(error)

        if isinstance(error, AuditLogNotFoundError):
            span.set_status(Status(StatusCode.NOT_FOUND, str(error)))
            log_level = "warning"
        else:  # AuditLogAccessDeniedError
            span.set_status(Status(StatusCode.PERMISSION_DENIED, str(error)))
            log_level = "warning"

        # Log at appropriate level
        log_method = getattr(self.logger, log_level)
        log_method(
            str(error),
            extra={
                "log_id": log_id,
                "actor_id": actor_id,
                "trace_id": span.get_span_context().trace_id,
            },
        )

        # Record metrics
        self._record_metrics(
            "not_found" if isinstance(error, AuditLogNotFoundError) else "access_denied"
        )

    def _handle_unexpected_error(
        self, error: Exception, log_id: str, actor_id: Optional[str], span: trace.Span
    ) -> None:
        """Handle unexpected errors."""
        span.record_exception(error)
        span.set_status(Status(StatusCode.ERROR, f"Unexpected error: {str(error)}"))

        self.logger.error(
            "Unexpected error retrieving audit log",
            extra={
                "error": str(error),
                "error_type": type(error).__name__,
                "log_id": log_id,
                "actor_id": actor_id,
                "trace_id": span.get_span_context().trace_id,
            },
            exc_info=True,
        )

        # Record metrics
        self._record_metrics("error")
