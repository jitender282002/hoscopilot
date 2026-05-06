"""Use case for cleaning up old AI agent logs with comprehensive observability."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import opentelemetry.trace as trace
from opentelemetry.trace.status import Status, StatusCode
from pydantic import BaseModel, Field, field_validator

from app.domain.ai_agent_logs.exceptions import AIAgentLogCleanupError


class CleanupConfig(BaseModel):
    """Configuration for AI agent logs cleanup."""

    retention_days: int = Field(
        default=30, ge=1, le=365, description="Number of days of logs to retain"
    )
    batch_size: int = Field(
        default=100,
        ge=10,
        le=1000,
        description="Number of logs to process in a single batch",
    )
    dry_run: bool = Field(
        default=False, description="If True, simulate cleanup without making changes"
    )

    @field_validator("retention_days")
    @classmethod
    def validate_retention_days(cls, v):
        """Ensure retention period is reasonable."""
        if v < 1:
            raise ValueError("Retention period must be at least 1 day")
        if v > 365:
            raise ValueError("Retention period cannot exceed 365 days")
        return v


class CleanupResult(BaseModel):
    """Result of the cleanup operation."""

    logs_deleted: int = 0
    batches_processed: int = 0
    start_time: datetime
    end_time: Optional[datetime] = None
    success: bool = False
    error: Optional[str] = None

    def duration_seconds(self) -> float:
        """Calculate the duration of the cleanup in seconds."""
        if not self.end_time:
            return 0.0
        return (self.end_time - self.start_time).total_seconds()


class CleanupOldAIAgentLogsUseCase:
    """
    Use case for cleaning up old AI agent logs with comprehensive observability.

    Handles:
    - Input validation
    - Batch processing
    - Error handling and retries
    - Tracing and logging
    - Performance monitoring
    """

    def __init__(
        self,
        ai_agent_logs_repository: Any,
        settings: Any,
        logger: Any,
        tracer: Any,
        metrics_client: Any = None,
    ):
        self.ai_agent_logs_repository = ai_agent_logs_repository
        self.settings = settings
        self.logger = logger
        self.tracer = tracer
        self.metrics_client = metrics_client

    async def execute(self, config: Dict[str, Any]) -> CleanupResult:
        """
        Clean up old AI agent logs based on retention policy with comprehensive observability.

        Args:
            config: Configuration dictionary with cleanup parameters

        Returns:
            CleanupResult: Result of the cleanup operation

        Raises:
            AIAgentLogCleanupError: If cleanup fails due to invalid input or system error
        """
        result = CleanupResult(start_time=datetime.now(timezone.utc))

        with self.tracer.start_as_current_span("ai_agent_logs.cleanup") as span:
            try:
                # 1. Validate and parse input
                cleanup_config = self._validate_config(config, span)

                # 2. Log start of cleanup
                self._log_cleanup_start(cleanup_config, span)

                # 3. Process in batches
                result = await self._process_batches(cleanup_config, result, span)

                # 4. Mark as successful
                result.success = True
                span.set_status(Status(StatusCode.OK, "Cleanup completed successfully"))

                return result

            except Exception as e:
                error_msg = f"AI agent logs cleanup failed: {str(e)}"
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, error_msg))

                result.error = error_msg
                result.success = False

                self.logger.error(
                    error_msg,
                    extra={
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "trace_id": span.get_span_context().trace_id,
                    },
                    exc_info=True,
                )

                if not isinstance(e, AIAgentLogCleanupError):
                    raise AIAgentLogCleanupError(error_msg) from e

                self._record_metrics("error", result, cleanup_config, span)
                raise e

            finally:
                # 5. Finalize and log results
                result.end_time = datetime.now(timezone.utc)
                self._log_cleanup_result(result, cleanup_config, span)
                self._record_metrics(
                    "success" if result.success else "error",
                    result,
                    cleanup_config,
                    span,
                )

    def _validate_config(
        self, config: Dict[str, Any], span: trace.Span
    ) -> CleanupConfig:
        """Validate and parse the cleanup configuration."""
        try:
            cleanup_config = CleanupConfig(**config)

            # Add config to span
            span.set_attributes(
                {
                    "ai_agent_logs.cleanup.retention_days": cleanup_config.retention_days,
                    "ai_agent_logs.cleanup.batch_size": cleanup_config.batch_size,
                    "ai_agent_logs.cleanup.dry_run": cleanup_config.dry_run,
                }
            )

            return cleanup_config

        except Exception as e:
            error_msg = f"Invalid cleanup configuration: {str(e)}"
            span.record_exception(e)
            span.set_status(Status(StatusCode.INVALID_ARGUMENT, error_msg))
            raise AIAgentLogCleanupError(error_msg) from e

    def _log_cleanup_start(self, config: CleanupConfig, span: trace.Span) -> None:
        """Log the start of the cleanup process."""
        self.logger.info(
            "Starting AI agent logs cleanup",
            extra={
                "retention_days": config.retention_days,
                "batch_size": config.batch_size,
                "dry_run": config.dry_run,
                "trace_id": span.get_span_context().trace_id,
            },
        )

    async def _process_batches(
        self, config: CleanupConfig, result: CleanupResult, span: trace.Span
    ) -> CleanupResult:
        """Process logs in batches for cleanup."""
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=config.retention_days)

        # Add cutoff date to span
        span.set_attribute("ai_agent_logs.cleanup.cutoff_date", cutoff_date.isoformat())

        self.logger.info(
            f"Cleaning up AI agent logs older than {cutoff_date.isoformat()}",
            extra={
                "cutoff_date": cutoff_date.isoformat(),
                "trace_id": span.get_span_context().trace_id,
            },
        )

        # Process in batches until no more logs to delete
        while True:
            with self.tracer.start_as_current_span(
                "ai_agent_logs.cleanup_batch"
            ) as batch_span:
                try:
                    # Get batch of logs to delete
                    logs_to_delete = await self.ai_agent_logs_repository.list_old_logs(
                        cutoff_date=cutoff_date, limit=config.batch_size
                    )

                    if not logs_to_delete:
                        self.logger.debug("No more logs to clean up")
                        break

                    batch_span.set_attributes(
                        {
                            "ai_agent_logs.cleanup.batch_size": len(logs_to_delete),
                            "ai_agent_logs.cleanup.batch_number": result.batches_processed
                            + 1,
                        }
                    )

                    batch_ids = [str(log.id) for log in logs_to_delete]

                    if not config.dry_run:
                        # Delete batch
                        await self.ai_agent_logs_repository.delete_batch(batch_ids)

                        # Update metrics and result
                        result.logs_deleted += len(batch_ids)
                        if self.metrics_client:
                            self.metrics_client.increment(
                                "ai_agent_logs.cleanup.batch_deleted",
                                value=len(batch_ids),
                                tags={"batch_size": len(batch_ids)},
                            )

                    result.batches_processed += 1

                    self.logger.info(
                        f"Processed batch of {len(batch_ids)} AI agent logs",
                        extra={
                            "batch_size": len(batch_ids),
                            "total_deleted": result.logs_deleted,
                            "batch_number": result.batches_processed,
                            "dry_run": config.dry_run,
                            "trace_id": batch_span.get_span_context().trace_id,
                        },
                    )

                except Exception as e:
                    error_msg = f"Failed to process batch: {str(e)}"
                    batch_span.record_exception(e)
                    batch_span.set_status(Status(StatusCode.ERROR, error_msg))

                    self.logger.error(
                        error_msg,
                        extra={
                            "error": str(e),
                            "error_type": type(e).__name__,
                            "batch_number": result.batches_processed + 1,
                            "trace_id": batch_span.get_span_context().trace_id,
                        },
                        exc_info=True,
                    )

                    if not isinstance(e, AIAgentLogCleanupError):
                        raise AIAgentLogCleanupError(error_msg) from e
                    raise

        return result

    def _log_cleanup_result(
        self, result: CleanupResult, config: CleanupConfig, span: trace.Span
    ) -> None:
        """Log the results of the cleanup process."""
        duration = result.duration_seconds()

        log_extra = {
            "duration_seconds": round(duration, 2),
            "logs_deleted": result.logs_deleted,
            "batches_processed": result.batches_processed,
            "retention_days": config.retention_days,
            "dry_run": config.dry_run,
            "success": result.success,
            "trace_id": span.get_span_context().trace_id,
        }

        if result.error:
            log_extra["error"] = result.error
            log_method = self.logger.error
            message = "AI agent logs cleanup failed"
        elif result.logs_deleted > 0:
            log_method = self.logger.info
            message = "AI agent logs cleanup completed successfully"
        else:
            log_method = self.logger.info
            message = "No AI agent logs needed cleanup"

        log_method(
            message,
            extra=log_extra,
        )

    def _record_metrics(
        self,
        status: str,
        result: CleanupResult,
        config: CleanupConfig,
        span: trace.Span,
    ) -> None:
        """Record metrics for the cleanup operation."""
        if not self.metrics_client:
            return

        try:
            duration = result.duration_seconds()
            tags = {
                "status": status,
                "dry_run": str(config.dry_run).lower(),
            }

            # Record operation count
            self.metrics_client.increment(
                "ai_agent_logs.cleanup.operation_count", tags=tags
            )

            # Record operation duration
            if duration > 0:
                self.metrics_client.timing(
                    "ai_agent_logs.cleanup.duration_seconds",
                    duration * 1000,  # Convert to milliseconds
                    tags=tags,
                )

            # Record logs deleted
            if result.logs_deleted > 0:
                self.metrics_client.increment(
                    "ai_agent_logs.cleanup.logs_deleted",
                    value=result.logs_deleted,
                    tags=tags,
                )

            # Record batches processed
            if result.batches_processed > 0:
                self.metrics_client.increment(
                    "ai_agent_logs.cleanup.batches_processed",
                    value=result.batches_processed,
                    tags=tags,
                )

        except Exception as e:
            self.logger.warning(
                "Failed to record metrics for AI agent logs cleanup",
                extra={
                    "error": str(e),
                    "trace_id": span.get_span_context().trace_id,
                },
                exc_info=True,
            )
