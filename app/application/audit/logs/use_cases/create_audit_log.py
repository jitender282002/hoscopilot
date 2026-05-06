"""Use case for creating audit logs with comprehensive observability."""
from __future__ import annotations

import asyncio
import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Callable, TypeVar, cast

import opentelemetry.trace as trace
from opentelemetry.trace.span import Span
from opentelemetry.trace.status import Status, StatusCode
from pydantic import BaseModel, Field, field_validator

from app.domain.audit.logs.entities import AuditLog
from app.domain.audit.logs.exceptions import (
    AuditLogValidationError,
    AuditLogCreationError,
    AuditLogTransientError,
)
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum

# Type variable for generic return type
T = TypeVar("T")

# Constants for metrics and tracing
METRIC_PREFIX = "audit_log.create"
TRACE_PREFIX = "audit_logs.create"

# Default retry configuration
DEFAULT_RETRY_ATTEMPTS = 3
DEFAULT_RETRY_DELAY = 1.0  # seconds


class CreateAuditLogDTO(BaseModel):
    """Data transfer object for creating audit logs."""

    action: str = Field(..., description="Type of action performed")
    target_type: str = Field(..., description="Type of target entity")
    target_id: str = Field(..., description="ID of the target entity")
    actor_admin_id: Optional[int] = Field(
        None, description="ID of the admin actor performing the action"
    )
    actor_org_user_id: Optional[int] = Field(
        None, description="ID of the org user actor performing the action"
    )
    organization_id: int = Field(..., description="Organization ID context")
    details: Dict[str, Any] = Field(
        default_factory=dict, description="Additional details about the event"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )
    ip_address: Optional[str] = Field(None, description="IP address of the actor")
    user_agent: Optional[str] = Field(None, description="User agent string")
    severity: Optional[str] = Field(None, description="Severity level")

    @field_validator("action")
    @classmethod
    def validate_action(cls, v):
        """Validate that action is a valid AuditActionEnum."""
        try:
            return AuditActionEnum(v).value
        except ValueError as e:
            raise ValueError(
                f"Invalid action: {v}. Must be one of {[e.value for e in AuditActionEnum]}"
            ) from e

    @field_validator("target_type")
    @classmethod
    def validate_target_type(cls, v):
        """Validate that target_type is a valid AuditTargetTypeEnum."""
        try:
            return AuditTargetTypeEnum(v).value
        except ValueError as e:
            raise ValueError(
                f"Invalid target type: {v}. Must be one of {[e.value for e in AuditTargetTypeEnum]}"
            ) from e


class CreateAuditLogUseCase:
    """
    Use case for creating a new audit log entry with comprehensive observability.

    Handles:
    - Input validation
    - Transaction management
    - Error handling
    - Tracing and logging
    - Performance monitoring
    """

    def __init__(
        self,
        audit_log_repository: Any,
        unit_of_work: Any,
        logger: Any,
        tracer: Any,
        metrics_client: Any = None,
    ):
        self.audit_log_repository = audit_log_repository
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.tracer = tracer
        self.metrics_client = metrics_client

    async def execute(self, log_data: Dict[str, Any]) -> AuditLog:
        """
        Create a new audit log entry with comprehensive observability.

        Args:
            log_data: Dictionary containing log data

        Returns:
            AuditLog: The created audit log entry

        Raises:
            AuditLogValidationError: If input validation fails
            AuditLogCreationError: If log creation fails due to a non-transient error
            AuditLogTransientError: If log creation fails due to a transient error
            Exception: For any other unexpected errors
        """
        # Generate a unique request ID for this operation
        request_id = self._generate_request_id(log_data)

        with self.tracer.start_as_current_span(
            f"{TRACE_PREFIX}.execute",
            attributes={
                f"{TRACE_PREFIX}.request_id": request_id,
                f"{TRACE_PREFIX}.start_time": datetime.now(timezone.utc).isoformat(),
            },
        ) as span:
            try:
                # 1. Validate and parse input with retry for transient errors
                create_dto = await self._execute_with_retry(
                    lambda: self._validate_and_parse_input(log_data, span),
                    "input_validation",
                    span,
                )

                # 2. Add additional context to span
                span.set_attributes(
                    {
                        f"{TRACE_PREFIX}.action": create_dto.action,
                        f"{TRACE_PREFIX}.target_type": create_dto.target_type,
                        f"{TRACE_PREFIX}.target_id": create_dto.target_id,
                        f"{TRACE_PREFIX}.actor_admin_id": str(create_dto.actor_admin_id) if create_dto.actor_admin_id else "None",
                        f"{TRACE_PREFIX}.actor_org_user_id": str(create_dto.actor_org_user_id) if create_dto.actor_org_user_id else "None",
                        f"{TRACE_PREFIX}.organization_id": str(create_dto.organization_id),
                        f"{TRACE_PREFIX}.has_details": str(
                            bool(create_dto.details)
                        ).lower(),
                    }
                )

                # 3. Record start of audit log creation
                span.add_event(
                    "audit_log_creation_started",
                    {
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "action": create_dto.action,
                        "target_type": create_dto.target_type,
                    },
                )

                # 4. Create audit log entry with retry for transient errors
                audit_log = await self._execute_with_retry(
                    lambda: self._create_audit_log(create_dto, span),
                    "audit_log_creation",
                    span,
                )

                # 5. Record success metrics and log
                self._record_success_metrics(create_dto, span)
                self._log_success(audit_log, span)

                # 6. Record completion event
                span.add_event(
                    "audit_log_created",
                    {
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "audit_log_id": str(audit_log.id),
                        "duration_ms": (
                            datetime.now(timezone.utc) - audit_log.created_at
                        ).total_seconds()
                        * 1000,
                    },
                )

                return audit_log

            except AuditLogValidationError as e:
                self._handle_validation_error(e, log_data, span)
                raise

            except AuditLogTransientError as e:
                self._handle_transient_error(e, log_data, span)
                raise

            except Exception as e:
                self._handle_unexpected_error(e, log_data, span)
                raise AuditLogCreationError(
                    f"Failed to create audit log: {str(e)}"
                ) from e

    def _validate_and_parse_input(
        self, log_data: Dict[str, Any], span: trace.Span
    ) -> CreateAuditLogDTO:
        """Validate and parse input data."""
        try:
            # Add input data to span for debugging
            span.set_attributes(
                {
                    "audit_log.input_data": str(log_data)[
                        :1000
                    ],  # Truncate if too long
                }
            )

            # Validate and parse input
            create_dto = CreateAuditLogDTO(**log_data)

            # Add parsed data to span
            span.set_attributes(
                {
                    "audit_log.action": create_dto.action,
                    "audit_log.target_type": create_dto.target_type,
                    "audit_log.target_id": create_dto.target_id,
                    "audit_log.actor_admin_id": create_dto.actor_admin_id,
                    "audit_log.actor_org_user_id": create_dto.actor_org_user_id,
                    "audit_log.organization_id": create_dto.organization_id,
                    "audit_log.ip_address": create_dto.ip_address,
                    "audit_log.severity": create_dto.severity,
                }
            )

            return create_dto

        except Exception as e:
            error_msg = f"Invalid audit log data: {str(e)}"
            span.record_exception(e)
            span.set_status(Status(StatusCode.ERROR, error_msg))
            raise AuditLogValidationError(error_msg) from e

    async def _create_audit_log(
        self, create_dto: CreateAuditLogDTO, span: trace.Span
    ) -> AuditLog:
        """Create audit log entry.
        
        Uses the repository directly which has its own session management
        (similar to SecurityLogsRepository pattern) for independent transaction handling.
        """
        try:
            self.logger.info(
                "Creating audit log entry",
                extra={
                    "action": create_dto.action,
                    "target_type": create_dto.target_type,
                    "target_id": create_dto.target_id,
                    "actor_admin_id": create_dto.actor_admin_id,
                    "actor_org_user_id": create_dto.actor_org_user_id,
                    "organization_id": create_dto.organization_id,
                    "trace_id": span.get_span_context().trace_id,
                    "span_id": span.get_span_context().span_id,
                },
            )

            # Create audit log entity
            audit_log = AuditLog(
                action=create_dto.action,
                target_type=create_dto.target_type,
                target_id=create_dto.target_id,
                actor_admin_id=create_dto.actor_admin_id,
                actor_org_user_id=create_dto.actor_org_user_id,
                organization_id=create_dto.organization_id,
                details=create_dto.details,
                metadata=create_dto.metadata,
                ip_address=create_dto.ip_address,
                user_agent=create_dto.user_agent,
                severity=create_dto.severity,
            )

            # Save using repository - it handles its own session/commit
            created_log = await self.audit_log_repository.create(audit_log)

            # Log success
            self.logger.info(
                "Successfully created audit log",
                extra={
                    "audit_log_id": str(created_log.id),
                    "action": created_log.action,
                    "target_type": created_log.target_type,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            span.set_status(Status(StatusCode.OK, "Audit log created successfully"))
            return created_log

        except Exception as e:
            span.record_exception(e)
            span.set_status(
                Status(StatusCode.ERROR, f"Failed to create audit log: {str(e)}")
            )
            self.logger.error(
                "Failed to create audit log",
                extra={
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "action": create_dto.action,
                    "target_type": create_dto.target_type,
                    "trace_id": span.get_span_context().trace_id,
                },
                exc_info=True,
            )
            raise

    def _generate_request_id(self, log_data: Dict[str, Any]) -> str:
        """Generate a deterministic request ID based on log data."""
        data_str = json.dumps(log_data, sort_keys=True)
        return hashlib.md5(data_str.encode()).hexdigest()

    async def _execute_with_retry(
        self,
        func: Callable[..., T],
        operation_name: str,
        parent_span: Span,
        max_attempts: int = DEFAULT_RETRY_ATTEMPTS,
        initial_delay: float = DEFAULT_RETRY_DELAY,
    ) -> T:
        """
        Execute a function with retry logic for transient errors.

        Args:
            func: The function to execute
            operation_name: Name of the operation for logging
            parent_span: Parent OpenTelemetry span
            max_attempts: Maximum number of retry attempts
            initial_delay: Initial delay between retries in seconds

        Returns:
            The result of the function execution

        Raises:
            AuditLogTransientError: If all retry attempts fail
            Exception: For non-transient errors
        """
        last_error = None

        for attempt in range(1, max_attempts + 1):
            with self.tracer.start_as_current_span(
                f"{TRACE_PREFIX}.retry_attempt",
                context=trace.set_span_in_context(parent_span),
            ) as span:
                try:
                    span.set_attributes(
                        {
                            f"{TRACE_PREFIX}.attempt": attempt,
                            f"{TRACE_PREFIX}.operation": operation_name,
                        }
                    )

                    # Execute the function
                    result = func()
                    # If result is a coroutine, await it
                    if asyncio.iscoroutine(result):
                        result = await result

                    # If we got here, the operation succeeded
                    span.set_status(
                        Status(StatusCode.OK, f"{operation_name} succeeded")
                    )
                    return cast(T, result)

                except AuditLogTransientError as e:
                    last_error = e
                    if attempt >= max_attempts:
                        break

                    # Calculate backoff with jitter
                    delay = self._calculate_retry_delay(attempt, initial_delay)

                    # Log the transient error
                    self.logger.warning(
                        f"Transient error in {operation_name}, retrying in {delay:.2f}s "
                        f"(attempt {attempt}/{max_attempts})",
                        extra={
                            "error": str(e),
                            "error_type": type(e).__name__,
                            "attempt": attempt,
                            "max_attempts": max_attempts,
                            "next_retry_in": delay,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    # Record retry metric
                    self._record_retry_metric(operation_name, attempt, e, span)

                    # Wait before retrying
                    await asyncio.sleep(delay)

                except Exception as e:
                    # For non-transient errors, re-raise immediately
                    span.record_exception(e)
                    span.set_status(
                        Status(StatusCode.ERROR, f"{operation_name} failed")
                    )
                    raise

        # If we get here, all retry attempts failed
        error_msg = (
            f"Operation '{operation_name}' failed after {max_attempts} attempts. "
            f"Last error: {str(last_error) if last_error else 'Unknown error'}"
        )
        raise AuditLogTransientError(error_msg) from last_error

    def _calculate_retry_delay(
        self,
        attempt: int,
        base_delay: float,
        max_delay: float = 30.0,
        jitter: float = 0.2,
    ) -> float:
        """
        Calculate exponential backoff with jitter.

        Args:
            attempt: Current attempt number (1-based)
            base_delay: Base delay in seconds
            max_delay: Maximum delay in seconds
            jitter: Jitter factor (0-1)

        Returns:
            Delay in seconds
        """
        # Exponential backoff: base_delay * 2^(attempt-1)
        delay = min(base_delay * (2 ** (attempt - 1)), max_delay)

        # Add jitter: +/- (jitter * delay)
        if jitter > 0:
            import random

            jitter_amount = delay * jitter
            delay = random.uniform(delay - jitter_amount, delay + jitter_amount)

        return max(0.1, min(delay, max_delay))

    def _record_metrics(
        self,
        action: str,
        target_type: str,
        status: str,
        duration_seconds: Optional[float] = None,
        error_type: Optional[str] = None,
    ) -> None:
        """
        Record metrics for audit log operations.

        Args:
            action: The audit action being performed
            target_type: Type of the target entity
            status: Operation status (success, error, validation_error, etc.)
            duration_seconds: Optional duration of the operation
            error_type: Type of error if status is an error
        """
        if not self.metrics_client:
            return

        try:
            # Base tags
            tags = {
                "action": action,
                "target_type": target_type,
                "status": status,
            }

            # Add error type if provided
            if error_type:
                tags["error_type"] = error_type

            # Increment counter
            self.metrics_client.increment(
                f"{METRIC_PREFIX}.total",
                tags=tags,
            )

            # Record duration if provided
            if duration_seconds is not None:
                self.metrics_client.timing(
                    f"{METRIC_PREFIX}.duration_seconds",
                    value=duration_seconds,
                    tags=tags,
                )

                # Also record a histogram for better percentile analysis
                self.metrics_client.histogram(
                    f"{METRIC_PREFIX}.duration_histogram_seconds",
                    value=duration_seconds,
                    tags=tags,
                )

        except Exception as e:
            self.logger.warning(
                "Failed to record metrics",
                extra={
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "action": action,
                    "target_type": target_type,
                    "status": status,
                },
            )

    def _record_success_metrics(
        self, create_dto: CreateAuditLogDTO, span: Span
    ) -> None:
        """Record success metrics for audit log creation."""
        try:
            # Try to get duration from span if available
            if hasattr(span, 'start_time') and span.start_time:
                duration = (datetime.now(timezone.utc) - span.start_time).total_seconds()
            else:
                duration = None
        except Exception:
            duration = None
            
        self._record_metrics(
            action=create_dto.action,
            target_type=create_dto.target_type,
            status="success",
            duration_seconds=duration,
        )

    def _record_retry_metric(
        self, operation_name: str, attempt: int, error: Exception, span: Span
    ) -> None:
        """Record metrics for retry attempts."""
        if not self.metrics_client:
            return

        try:
            self.metrics_client.increment(
                f"{METRIC_PREFIX}.retry_attempt",
                tags={
                    "operation": operation_name,
                    "attempt": str(attempt),
                    "error_type": type(error).__name__,
                    "status": "retry",
                },
            )
        except Exception as e:
            self.logger.warning(
                "Failed to record retry metric",
                extra={
                    "error": str(e),
                    "operation": operation_name,
                    "attempt": attempt,
                    "original_error": str(error),
                    "trace_id": span.get_span_context().trace_id,
                },
            )

    def _log_success(self, audit_log: AuditLog, span: Span) -> None:
        """Log successful audit log creation."""
        self.logger.info(
            "Audit log created successfully",
            extra={
                "audit_log_id": str(audit_log.id),
                "action": audit_log.action,
                "target_type": audit_log.target_type,
                "target_id": audit_log.target_id,
                "actor_admin_id": audit_log.actor_admin_id,
                "actor_org_user_id": audit_log.actor_org_user_id,
                "organization_id": audit_log.organization_id,
                "trace_id": span.get_span_context().trace_id,
                "span_id": format(span.get_span_context().span_id, "016x"),
                "duration_ms": (
                    datetime.now(timezone.utc) - audit_log.created_at
                ).total_seconds()
                * 1000,
            },
        )

    def _handle_validation_error(
        self, error: AuditLogValidationError, log_data: Dict[str, Any], span: Span
    ) -> None:
        """Handle validation errors."""
        # Log the validation error
        self.logger.warning(
            "Audit log validation failed",
            extra={
                "error": str(error),
                "error_type": type(error).__name__,
                "input_data": self._sanitize_log_data(log_data),
                "trace_id": span.get_span_context().trace_id,
                "span_id": format(span.get_span_context().span_id, "016x"),
            },
            exc_info=True,
        )

        # Record metrics
        self._record_metrics(
            action=log_data.get("action", "unknown"),
            target_type=log_data.get("target_type", "unknown"),
            status="validation_error",
            error_type=type(error).__name__,
        )

        # Update span status
        span.record_exception(error)
        span.set_status(Status(StatusCode.ERROR, f"Validation failed: {str(error)}"))

    def _handle_transient_error(
        self, error: AuditLogTransientError, log_data: Dict[str, Any], span: Span
    ) -> None:
        """Handle transient errors with retry information."""
        # Log the transient error
        self.logger.error(
            "Transient error creating audit log",
            extra={
                "error": str(error),
                "error_type": type(error).__name__,
                "input_data": self._sanitize_log_data(log_data),
                "trace_id": span.get_span_context().trace_id,
                "span_id": format(span.get_span_context().span_id, "016x"),
                "is_retryable": True,
            },
            exc_info=True,
        )

        # Record metrics
        self._record_metrics(
            action=log_data.get("action", "unknown"),
            target_type=log_data.get("target_type", "unknown"),
            status="transient_error",
            error_type=type(error).__name__,
        )

        # Update span status
        span.record_exception(error)
        span.set_status(Status(StatusCode.ERROR, f"Transient error: {str(error)}"))

    def _handle_unexpected_error(
        self, error: Exception, log_data: Dict[str, Any], span: Span
    ) -> None:
        """Handle unexpected errors during audit log creation."""
        # Log the unexpected error
        self.logger.error(
            "Unexpected error creating audit log",
            extra={
                "error": str(error),
                "error_type": type(error).__name__,
                "input_data": self._sanitize_log_data(log_data),
                "trace_id": span.get_span_context().trace_id,
                "span_id": format(span.get_span_context().span_id, "016x"),
                "is_retryable": False,
            },
            exc_info=True,
        )

        # Record metrics
        self._record_metrics(
            action=log_data.get("action", "unknown"),
            target_type=log_data.get("target_type", "unknown"),
            status="error",
            error_type=type(error).__name__,
        )

        # Update span status
        span.record_exception(error)
        span.set_status(Status(StatusCode.ERROR, f"Unexpected error: {str(error)}"))

    def _sanitize_log_data(self, log_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize log data to prevent sensitive information leakage."""
        if not isinstance(log_data, dict):
            return {"invalid_data": str(log_data)[:500]}

        # Create a copy to avoid modifying the original
        sanitized = log_data.copy()

        # Remove or mask sensitive fields
        sensitive_fields = ["password", "token", "secret", "api_key"]

        for key in sanitized:
            key_lower = key.lower()
            if any(sensitive in key_lower for sensitive in sensitive_fields):
                sanitized[key] = "[REDACTED]"
            elif isinstance(sanitized[key], dict):
                sanitized[key] = self._sanitize_log_data(sanitized[key])
            elif isinstance(sanitized[key], (list, tuple)):
                sanitized[key] = [
                    self._sanitize_log_data(item)
                    if isinstance(item, dict)
                    else "[REDACTED]"
                    if any(
                        sensitive in str(key).lower() for sensitive in sensitive_fields
                    )
                    else item
                    for item in sanitized[key]
                ]

        return sanitized
