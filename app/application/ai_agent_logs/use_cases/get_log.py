"""Use case for retrieving AI agent logs with comprehensive observability."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import UUID

import opentelemetry.trace as trace
from opentelemetry.trace.status import Status, StatusCode
from pydantic import BaseModel, Field

from app.domain.ai_agent_logs.exceptions import (
    AIAgentLogNotFoundError,
    AIAgentLogValidationError,
)


class GetLogConfig(BaseModel):
    """Configuration for retrieving an AI agent log."""

    include_metadata: bool = Field(
        default=True, description="Whether to include metadata in the response"
    )
    include_raw_data: bool = Field(
        default=False, description="Whether to include raw data in the response"
    )


class GetLogResult(BaseModel):
    """Result of the get log operation."""

    log: Optional[Dict[str, Any]] = None
    found: bool = False
    start_time: datetime
    end_time: Optional[datetime] = None
    success: bool = False
    error: Optional[str] = None

    def duration_seconds(self) -> float:
        """Calculate the duration of the operation in seconds."""
        if not self.end_time:
            return 0.0
        return (self.end_time - self.start_time).total_seconds()


class GetAIAgentLogUseCase:
    """
    Use case for retrieving an AI agent log with comprehensive observability.

    Handles:
    - Input validation
    - Caching
    - Error handling
    - Tracing and logging
    - Performance monitoring
    """

    def __init__(
        self,
        ai_agent_logs_repository: Any,
        logger: Any,
        tracer: Any,
        metrics_client: Any = None,
        cache: Any = None,
    ):
        self.ai_agent_logs_repository = ai_agent_logs_repository
        self.logger = logger
        self.tracer = tracer
        self.metrics_client = metrics_client
        self.cache = cache

    async def execute(
        self, log_id: str, config: Optional[Dict[str, Any]] = None
    ) -> GetLogResult:
        """
        Retrieve an AI agent log by ID with comprehensive observability.

        Args:
            log_id: The ID of the log to retrieve
            config: Optional configuration for the operation

        Returns:
            GetLogResult: Result containing the log if found

        Raises:
            AIAgentLogValidationError: If the log ID is invalid
            AIAgentLogNotFoundError: If the log is not found
        """
        result = GetLogResult(start_time=datetime.now(timezone.utc))

        with self.tracer.start_as_current_span("ai_agent_logs.get_log") as span:
            try:
                # 1. Validate and parse input
                log_id = self._validate_log_id(log_id, span)
                config = self._validate_config(config or {}, span)

                # 2. Try to get from cache if available
                cache_key = f"ai_agent_log:{log_id}"
                log = await self._get_from_cache(cache_key, span)

                if log is None:
                    # 3. Not in cache, get from repository
                    log = await self._get_from_repository(log_id, span)

                    # 4. Cache the result if we have a cache
                    await self._cache_result(cache_key, log, span)
                else:
                    # Record cache hit
                    self._record_cache_metrics("hit", span)

                # 5. Process and filter the result
                result.log = self._process_log(log, config, span)
                result.found = True
                result.success = True

                span.set_status(Status(StatusCode.OK, "Log retrieved successfully"))
                return result

            except AIAgentLogValidationError as e:
                error_msg = f"Validation error retrieving AI agent log: {str(e)}"
                span.record_exception(e)
                span.set_status(Status(StatusCode.INVALID_ARGUMENT, error_msg))
                result.error = error_msg
                self._log_error("validation", error_msg, e, span)
                raise

            except AIAgentLogNotFoundError as e:
                error_msg = f"AI agent log not found: {log_id}"
                span.record_exception(e)
                span.set_status(Status(StatusCode.NOT_FOUND, error_msg))
                result.error = error_msg
                self._log_warning("not_found", error_msg, span)
                raise

            except Exception as e:
                error_msg = f"Failed to retrieve AI agent log {log_id}: {str(e)}"
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, error_msg))
                result.error = error_msg
                self._log_error("retrieval", error_msg, e, span)

                if not isinstance(
                    e, (AIAgentLogValidationError, AIAgentLogNotFoundError)
                ):
                    raise AIAgentLogValidationError(error_msg) from e
                raise

            finally:
                # 6. Finalize and record metrics
                result.end_time = datetime.now(timezone.utc)
                self._record_metrics(result, span)
                self._log_result(result, span)

    def _validate_log_id(self, log_id: str, span: trace.Span) -> str:
        """Validate and normalize the log ID."""
        try:
            # Validate and normalize UUID
            log_uuid = UUID(log_id)
            normalized_id = str(log_uuid)

            span.set_attributes(
                {
                    "ai_agent_logs.get_log.log_id": normalized_id,
                }
            )

            return normalized_id

        except (ValueError, AttributeError) as e:
            error_msg = f"Invalid log ID format: {log_id}"
            raise AIAgentLogValidationError(error_msg) from e

    def _validate_config(
        self, config: Dict[str, Any], span: trace.Span
    ) -> GetLogConfig:
        """Validate and parse the get log configuration."""
        try:
            get_log_config = GetLogConfig(**config)

            # Add config to span
            span.set_attributes(
                {
                    "ai_agent_logs.get_log.include_metadata": get_log_config.include_metadata,
                    "ai_agent_logs.get_log.include_raw_data": get_log_config.include_raw_data,
                }
            )

            return get_log_config

        except Exception as e:
            error_msg = f"Invalid get log configuration: {str(e)}"
            span.record_exception(e)
            raise AIAgentLogValidationError(error_msg) from e

    async def _get_from_cache(
        self, cache_key: str, span: trace.Span
    ) -> Optional[Dict[str, Any]]:
        """Try to get the log from cache if available."""
        if not self.cache:
            return None

        try:
            with self.tracer.start_as_current_span(
                "ai_agent_logs.get_from_cache"
            ) as cache_span:
                cached = await self.cache.get(cache_key)
                if cached is not None:
                    self._record_cache_metrics("hit", cache_span)
                    return cached
                self._record_cache_metrics("miss", cache_span)
                return None
        except Exception as e:
            self.logger.warning(
                "Cache lookup failed, falling back to repository",
                extra={
                    "cache_key": cache_key,
                    "error": str(e),
                    "trace_id": span.get_span_context().trace_id,
                },
                exc_info=True,
            )
            return None

    async def _get_from_repository(
        self, log_id: str, span: trace.Span
    ) -> Dict[str, Any]:
        """Get the log from the repository."""
        with self.tracer.start_as_current_span(
            "ai_agent_logs.get_from_repository"
        ) as repo_span:
            log = await self.ai_agent_logs_repository.get_by_id(log_id)

            if not log:
                raise AIAgentLogNotFoundError(f"Log with ID {log_id} not found")

            # Convert to dict if it's an ORM model
            if hasattr(log, "to_dict"):
                log = log.to_dict()

            return log

    async def _cache_result(
        self, cache_key: str, log: Dict[str, Any], span: trace.Span
    ) -> None:
        """Cache the result if a cache is available."""
        if not self.cache or not log:
            return

        try:
            with self.tracer.start_as_current_span("ai_agent_logs.cache_result"):
                # Cache for 1 hour by default
                await self.cache.set(cache_key, log, expire=3600)
        except Exception as e:
            self.logger.warning(
                "Failed to cache AI agent log",
                extra={
                    "cache_key": cache_key,
                    "error": str(e),
                    "trace_id": span.get_span_context().trace_id,
                },
                exc_info=True,
            )

    def _process_log(
        self, log: Dict[str, Any], config: GetLogConfig, span: trace.Span
    ) -> Dict[str, Any]:
        """Process and filter the log based on configuration."""
        result = log.copy()

        # Remove raw data if not requested
        if not config.include_raw_data and "raw_data" in result:
            result.pop("raw_data")

        # Remove metadata if not requested
        if not config.include_metadata and "metadata" in result:
            result.pop("metadata")

        return result

    def _log_error(
        self, error_type: str, message: str, error: Exception, span: trace.Span
    ) -> None:
        """Log an error with context."""
        self.logger.error(
            message,
            extra={
                "error_type": error_type,
                "error": str(error),
                "error_class": error.__class__.__name__,
                "trace_id": span.get_span_context().trace_id,
            },
            exc_info=True,
        )

    def _log_warning(self, warning_type: str, message: str, span: trace.Span) -> None:
        """Log a warning with context."""
        self.logger.warning(
            message,
            extra={
                "warning_type": warning_type,
                "trace_id": span.get_span_context().trace_id,
            },
        )

    def _log_result(self, result: GetLogResult, span: trace.Span) -> None:
        """Log the result of the operation."""
        log_extra = {
            "duration_seconds": round(result.duration_seconds(), 4),
            "found": result.found,
            "success": result.success,
            "trace_id": span.get_span_context().trace_id,
        }

        if result.error:
            log_extra["error"] = result.error
            log_method = self.logger.error
            message = "Failed to retrieve AI agent log"
        else:
            log_method = self.logger.info
            message = "Successfully retrieved AI agent log"

        log_method(
            message,
            extra=log_extra,
        )

    def _record_metrics(self, result: GetLogResult, span: trace.Span) -> None:
        """Record metrics for the operation."""
        if not self.metrics_client:
            return

        try:
            tags = {
                "status": "success" if result.success else "error",
                "found": str(result.found).lower(),
            }

            # Record operation count
            self.metrics_client.increment(
                "ai_agent_logs.get_log.operation_count", tags=tags
            )

            # Record operation duration
            duration = result.duration_seconds()
            if duration > 0:
                self.metrics_client.timing(
                    "ai_agent_logs.get_log.duration_seconds",
                    duration * 1000,  # Convert to milliseconds
                    tags=tags,
                )

        except Exception as e:
            self.logger.warning(
                "Failed to record metrics for get log operation",
                extra={
                    "error": str(e),
                    "trace_id": span.get_span_context().trace_id,
                },
                exc_info=True,
            )

    def _record_cache_metrics(self, cache_result: str, span: trace.Span) -> None:
        """Record cache metrics."""
        if not self.metrics_client:
            return

        try:
            self.metrics_client.increment(
                "ai_agent_logs.get_log.cache",
                tags={"result": cache_result},
            )
        except Exception as e:
            self.logger.warning(
                "Failed to record cache metrics",
                extra={
                    "error": str(e),
                    "trace_id": span.get_span_context().trace_id,
                },
                exc_info=True,
            )
