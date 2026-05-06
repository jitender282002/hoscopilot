"""Use case for creating AI agent logs with comprehensive observability."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from pydantic import BaseModel, Field

from app.domain.ai_agent_logs.entities import AIAgentLog
from app.domain.ai_agent_logs.exceptions import (
    AIAgentLogValidationError,
    AIAgentLogCreateError,
)
from app.domain.ai_agent_logs.value_objects import LogLevel, AgentType


class CreateLogConfig(BaseModel):
    """Configuration for creating an AI agent log."""

    audit_enabled: bool = Field(
        True, description="Whether to create an audit log entry"
    )
    security_check: bool = Field(True, description="Whether to perform security checks")
    validate_input: bool = Field(True, description="Whether to validate input data")


@dataclass
class CreateLogResult:
    """Result of creating an AI agent log."""

    log: Optional[AIAgentLog] = None
    success: bool = True
    error: Optional[str] = None
    start_time: datetime = field(default_factory=lambda: datetime.now())
    end_time: Optional[datetime] = None

    def __post_init__(self):
        if self.end_time is None:
            self.end_time = datetime.now()

    @property
    def duration_ms(self) -> float:
        """Get the operation duration in milliseconds."""
        if not self.end_time:
            return 0.0
        return (self.end_time - self.start_time).total_seconds() * 1000


class CreateAIAgentLogUseCase:
    """Use case for creating a new AI agent log entry with comprehensive observability."""

    def __init__(
        self,
        ai_agent_logs_repository: Any,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
        tracer: Any,
        security_logger: Any,
        metrics_client: Any = None,
    ):
        self.ai_agent_logs_repository = ai_agent_logs_repository
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger
        self.tracer = tracer
        self.security_logger = security_logger
        self.metrics_client = metrics_client

    def _record_metrics(
        self, result: CreateLogResult, log_level: LogLevel, span: trace.Span
    ) -> None:
        """Record metrics for the create operation."""
        if not self.metrics_client:
            return

        try:
            # Record operation metrics
            self.metrics_client.increment("ai_agent_logs.create.count")
            self.metrics_client.timing(
                "ai_agent_logs.create.duration_ms", result.duration_ms
            )

            # Record log level metrics
            self.metrics_client.increment(
                f"ai_agent_logs.create.level.{log_level.name.lower()}"
            )

            if not result.success and result.error:
                self.metrics_client.increment("ai_agent_logs.create.errors")

        except Exception as e:
            self.logger.warning(
                f"Failed to record metrics: {e}", extra={"error": str(e)}
            )
            span.record_exception(e)

    def _validate_log_data(
        self, log_data: Dict[str, Any], span: trace.Span
    ) -> Dict[str, Any]:
        """Validate and sanitize log data."""
        # Add trace context to logs
        span_ctx = span.get_span_context()
        log_extra = {
            "trace_id": f"{span_ctx.trace_id:032x}",
            "span_id": f"{span_ctx.span_id:016x}",
        }

        # Validate required fields
        required_fields = ["agent_id", "session_id", "message", "log_level"]
        missing_fields = [
            f for f in required_fields if f not in log_data or not log_data[f]
        ]

        if missing_fields:
            error_msg = f"Missing required fields: {', '.join(missing_fields)}"
            self.logger.error(
                error_msg, extra={"missing_fields": missing_fields, **log_extra}
            )
            raise AIAgentLogValidationError(error_msg)

        # Sanitize input
        sanitized = log_data.copy()

        # Trim string fields
        for field in ["agent_id", "session_id", "user_id"]:
            if field in sanitized and isinstance(sanitized[field], str):
                sanitized[field] = sanitized[field].strip()
                if not sanitized[field]:
                    del sanitized[field]

        # Truncate long messages
        max_message_length = 10000
        if "message" in sanitized and len(sanitized["message"]) > max_message_length:
            self.logger.warning(
                f"Message truncated from {len(sanitized['message'])} to {max_message_length} characters",
                extra={"original_length": len(sanitized["message"]), **log_extra},
            )
            sanitized["message"] = sanitized["message"][:max_message_length]

        return sanitized

    async def _log_security_event(
        self, log_level: LogLevel, log_data: Dict[str, Any], span: trace.Span
    ) -> None:
        """Log security events for sensitive operations."""
        if log_level not in [LogLevel.ERROR, LogLevel.CRITICAL, LogLevel.WARNING]:
            return

        try:
            severity = "high"
            if log_level == LogLevel.WARNING:
                severity = "medium"
            elif log_level == LogLevel.ERROR:
                severity = "high"

            await self.security_logger.log_security_event(
                event_type=f"ai_agent_{log_level.name.lower()}_log",
                severity=severity,
                details={
                    "agent_id": log_data["agent_id"],
                    "session_id": log_data["session_id"],
                    "log_level": log_level.value,
                    "message_preview": (
                        log_data["message"][:100] + "..."
                        if len(log_data["message"]) > 100
                        else log_data["message"]
                    ),
                    "user_id": log_data.get("user_id"),
                    "trace_id": f"{span.get_span_context().trace_id:032x}",
                },
            )
        except Exception as e:
            self.logger.error(
                f"Failed to log security event: {e}",
                extra={"error": str(e), "log_level": log_level.value},
            )
            span.record_exception(e)

    async def execute(
        self, log_data: Dict[str, Any], config: Optional[Dict[str, Any]] = None
    ) -> CreateLogResult:
        """
        Create a new AI agent log entry with comprehensive observability.

        Args:
            log_data: Dictionary containing log data
            config: Optional configuration for the operation

        Returns:
            CreateLogResult: Result containing the created log and operation status

        Raises:
            AIAgentLogValidationError: If input validation fails
            AIAgentLogCreateError: If there's an error creating the log
        """
        result = CreateLogResult()

        with self.tracer.start_as_current_span("ai_agent_logs.create") as span:
            try:
                # Parse and validate config
                config = config or {}
                try:
                    config = CreateLogConfig(**config).dict()
                except Exception as e:
                    raise AIAgentLogValidationError(
                        f"Invalid configuration: {e}"
                    ) from e

                # Set span attributes
                span.set_attributes(
                    {
                        "ai_agent.id": log_data.get("agent_id", ""),
                        "ai_agent.session_id": log_data.get("session_id", ""),
                        "ai_agent.log_level": log_data.get("log_level", ""),
                        "ai_agent.agent_type": log_data.get("agent_type", ""),
                        "ai_agent.user_id": log_data.get("user_id", ""),
                        "ai_agent.config": str(config),
                    }
                )

                # Validate and sanitize input
                log_data = self._validate_log_data(log_data, span)

                # Parse log level
                try:
                    log_level = LogLevel(log_data["log_level"].upper())
                    span.set_attribute("ai_agent.log_level_valid", True)
                except ValueError as e:
                    error_msg = f"Invalid log level: {log_data['log_level']}"
                    self.logger.error(
                        error_msg, extra={"log_level": log_data["log_level"]}
                    )
                    raise AIAgentLogValidationError(error_msg) from e

                # Create log entry
                agent_log = AIAgentLog(
                    agent_id=log_data["agent_id"],
                    session_id=log_data["session_id"],
                    message=log_data["message"],
                    log_level=log_level,
                    agent_type=AgentType(log_data.get("agent_type", "GENERAL").upper()),
                    metadata=log_data.get("metadata", {}),
                    user_id=log_data.get("user_id"),
                    timestamp=log_data.get("timestamp", datetime.now(timezone.utc)),
                )

                span.set_attribute("ai_agent.log_id", str(agent_log.id))

                # Log security events for important log levels
                if config.get("security_check", True):
                    await self._log_security_event(log_level, log_data, span)

                async with self.unit_of_work:
                    # Save to repository
                    saved_log = await self.ai_agent_logs_repository.create(agent_log)
                    span.set_attribute("ai_agent.log_saved", True)

                    # Create domain event
                    from app.domain.ai_agent_logs.events import event_log_created
                    event = event_log_created(saved_log)
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                    # Update result
                    result.log = saved_log
                    result.success = True

                    # Record metrics
                    self._record_metrics(result, log_level, span)

                    # Log success
                    self.logger.info(
                        "AI agent log created successfully",
                        extra={
                            "log_id": str(saved_log.id),
                            "trace_id": f"{span.get_span_context().trace_id:032x}",
                        },
                    )

                    span.set_status(Status(StatusCode.OK, "Log created successfully"))
                    return result

            except AIAgentLogValidationError as e:
                error_msg = f"Validation error creating AI agent log: {str(e)}"
                self.logger.error(
                    error_msg,
                    extra={
                        "error": str(e),
                        "trace_id": f"{span.get_span_context().trace_id:032x}",
                    },
                )
                span.record_exception(e)
                span.set_status(Status(StatusCode.INVALID_ARGUMENT, str(e)))
                result.success = False
                result.error = error_msg
                raise AIAgentLogCreateError(error_msg) from e

            except Exception as e:
                error_msg = f"Failed to create AI agent log: {str(e)}"
                self.logger.exception(
                    error_msg,
                    extra={
                        "error": str(e),
                        "trace_id": f"{span.get_span_context().trace_id:032x}",
                    },
                )
                span.record_exception(e)
                span.set_status(Status(StatusCode.INTERNAL, str(e)))
                result.success = False
                result.error = error_msg
                raise AIAgentLogCreateError(error_msg) from e

            finally:
                result.end_time = datetime.now(timezone.utc)
                span.set_attributes(
                    {
                        "ai_agent_logs.create.success": result.success,
                        "ai_agent_logs.create.duration_ms": result.duration_ms,
                    }
                )

                if result.success and result.log:
                    span.set_attributes(
                        {
                            "ai_agent_logs.create.log_id": str(result.log.id),
                            "ai_agent_logs.create.log_level": result.log.log_level.value,
                        }
                    )
