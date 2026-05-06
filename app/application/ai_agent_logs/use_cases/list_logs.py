"""Use case for listing AI agent logs with comprehensive observability."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from pydantic import BaseModel, Field

from app.domain.ai_agent_logs.entities import AIAgentLog
from app.domain.ai_agent_logs.exceptions import (
    AIAgentLogValidationError,
    AIAgentLogListError,
)
from app.domain.ai_agent_logs.value_objects import LogLevel, AgentType


class ListLogsConfig(BaseModel):
    """Configuration for listing AI agent logs."""

    limit: int = Field(
        100, ge=1, le=1000, description="Maximum number of logs to return"
    )
    offset: int = Field(0, ge=0, description="Number of logs to skip")
    include_metadata: bool = Field(
        True, description="Whether to include metadata in the response"
    )
    include_raw_data: bool = Field(
        False, description="Whether to include raw data in the response"
    )


@dataclass
class ListLogsResult:
    """Result of listing AI agent logs."""

    logs: List[AIAgentLog] = field(default_factory=list)
    total_count: int = 0
    limit: int = 100
    offset: int = 0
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


class ListAIAgentLogsUseCase:
    """Use case for listing AI agent logs with filtering, pagination, and observability."""

    def __init__(
        self,
        ai_agent_logs_repository: Any,
        logger: Any,
        tracer: Any,
        metrics_client: Any = None,
    ):
        self.ai_agent_logs_repository = ai_agent_logs_repository
        self.logger = logger
        self.tracer = tracer
        self.metrics_client = metrics_client

    def _record_metrics(
        self, result: ListLogsResult, filters: Dict[str, Any], span: trace.Span
    ) -> None:
        """Record metrics for the list operation."""
        if not self.metrics_client:
            return

        try:
            # Record operation metrics
            self.metrics_client.increment("ai_agent_logs.list.count")
            self.metrics_client.gauge("ai_agent_logs.list.results", len(result.logs))
            self.metrics_client.timing(
                "ai_agent_logs.list.duration_ms", result.duration_ms
            )

            # Record filter metrics
            if filters.get("agent_type"):
                self.metrics_client.increment("ai_agent_logs.list.by_agent_type")
            if filters.get("log_level"):
                self.metrics_client.increment(
                    f"ai_agent_logs.list.by_level.{filters['log_level'].lower()}"
                )
            if filters.get("user_id"):
                self.metrics_client.increment("ai_agent_logs.list.by_user")

        except Exception as e:
            self.logger.warning(
                f"Failed to record metrics: {e}", extra={"error": str(e)}
            )
            span.record_exception(e)

    def _validate_filters(
        self,
        agent_id: Optional[str],
        session_id: Optional[str],
        log_level: Optional[str],
        agent_type: Optional[str],
        user_id: Optional[str],
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        span: trace.Span,
    ) -> Dict[str, Any]:
        """Validate and build filter parameters."""
        filters = {}

        # Add trace context to logs
        span_ctx = span.get_span_context()
        log_extra = {
            "trace_id": f"{span_ctx.trace_id:032x}",
            "span_id": f"{span_ctx.span_id:016x}",
        }

        # Validate and add filters
        if agent_id:
            if not isinstance(agent_id, str) or not agent_id.strip():
                raise AIAgentLogValidationError("Agent ID must be a non-empty string")
            filters["agent_id"] = agent_id.strip()

        if session_id:
            if not isinstance(session_id, str) or not session_id.strip():
                raise AIAgentLogValidationError("Session ID must be a non-empty string")
            filters["session_id"] = session_id.strip()

        if log_level:
            try:
                filters["log_level"] = LogLevel(log_level.upper())
            except ValueError as e:
                raise AIAgentLogValidationError(
                    f"Invalid log level: {log_level}"
                ) from e

        if agent_type:
            try:
                filters["agent_type"] = AgentType(agent_type.upper())
            except ValueError as e:
                raise AIAgentLogValidationError(
                    f"Invalid agent type: {agent_type}"
                ) from e

        if user_id:
            if not isinstance(user_id, str) or not user_id.strip():
                raise AIAgentLogValidationError("User ID must be a non-empty string")
            filters["user_id"] = user_id.strip()

        # Date validation
        now = datetime.now(timezone.utc)
        if start_date:
            if not isinstance(start_date, datetime):
                raise AIAgentLogValidationError("Start date must be a datetime object")
            if start_date > now:
                self.logger.warning(
                    f"Start date is in the future: {start_date}",
                    extra={"start_date": start_date.isoformat(), **log_extra},
                )
            filters["start_date"] = start_date

        if end_date:
            if not isinstance(end_date, datetime):
                raise AIAgentLogValidationError("End date must be a datetime object")
            if end_date > now:
                self.logger.warning(
                    f"End date is in the future: {end_date}",
                    extra={"end_date": end_date.isoformat(), **log_extra},
                )
            filters["end_date"] = end_date

        if start_date and end_date and start_date > end_date:
            error_msg = "Start date must be before end date"
            self.logger.error(
                error_msg,
                extra={
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                    **log_extra,
                },
            )
            raise AIAgentLogValidationError(error_msg)

        return filters

    async def execute(
        self,
        agent_id: Optional[str] = None,
        session_id: Optional[str] = None,
        log_level: Optional[str] = None,
        agent_type: Optional[str] = None,
        user_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0,
        config: Optional[Dict[str, Any]] = None,
    ) -> ListLogsResult:
        """
        List AI agent logs with filtering, pagination, and comprehensive observability.

        Args:
            agent_id: Filter by agent ID
            session_id: Filter by session ID
            log_level: Filter by log level (INFO, WARNING, ERROR, etc.)
            agent_type: Filter by agent type
            user_id: Filter by user ID
            start_date: Filter logs after this datetime
            end_date: Filter logs before this datetime
            limit: Maximum number of logs to return (1-1000)
            offset: Number of logs to skip
            config: Additional configuration options

        Returns:
            ListLogsResult: Result containing the list of logs and metadata

        Raises:
            AIAgentLogValidationError: If input validation fails
            AIAgentLogListError: If there's an error listing logs
        """
        result = ListLogsResult(limit=limit, offset=offset)

        with self.tracer.start_as_current_span("ai_agent_logs.list") as span:
            try:
                # Parse and validate config
                config = config or {}
                try:
                    config = ListLogsConfig(**config).dict()
                except Exception as e:
                    raise AIAgentLogValidationError(
                        f"Invalid configuration: {e}"
                    ) from e

                # Update result with config
                result.limit = config["limit"]
                result.offset = config["offset"]

                # Build and validate filters
                filters = self._validate_filters(
                    agent_id=agent_id,
                    session_id=session_id,
                    log_level=log_level,
                    agent_type=agent_type,
                    user_id=user_id,
                    start_date=start_date,
                    end_date=end_date,
                    span=span,
                )

                # Get total count
                total_count = await self.ai_agent_logs_repository.count(filters)
                result.total_count = total_count

                # Get logs from repository
                logs = await self.ai_agent_logs_repository.list(
                    filters=filters,
                    limit=result.limit,
                    offset=result.offset,
                )

                # Process logs based on config
                processed_logs = []
                for log in logs:
                    if not config["include_raw_data"] and hasattr(log, "raw_data"):
                        log = log.copy(update={"raw_data": None})
                    processed_logs.append(log)

                result.logs = processed_logs

                # Log success
                self.logger.info(
                    f"Retrieved {len(logs)}/{total_count} AI agent logs",
                    extra={
                        "filters": filters,
                        "limit": result.limit,
                        "offset": result.offset,
                        "count": len(logs),
                        "total_count": total_count,
                        "trace_id": f"{span.get_span_context().trace_id:032x}",
                    },
                )

                # Record metrics
                self._record_metrics(result, filters, span)

                span.set_status(Status(StatusCode.OK, "Logs listed successfully"))
                return result

            except AIAgentLogValidationError as e:
                error_msg = f"Validation error listing AI agent logs: {str(e)}"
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
                raise AIAgentLogListError(error_msg) from e

            except Exception as e:
                error_msg = f"Unexpected error listing AI agent logs: {str(e)}"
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
                raise AIAgentLogListError(error_msg) from e

            finally:
                result.end_time = datetime.now(timezone.utc)
                span.set_attributes(
                    {
                        "ai_agent_logs.list.count": len(result.logs),
                        "ai_agent_logs.list.total_count": result.total_count,
                        "ai_agent_logs.list.limit": result.limit,
                        "ai_agent_logs.list.offset": result.offset,
                        "ai_agent_logs.list.duration_ms": result.duration_ms,
                        "ai_agent_logs.list.success": result.success,
                    }
                )
