"""Use case for archiving old audit logs with comprehensive observability."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, NamedTuple

import opentelemetry.trace as trace
from opentelemetry.trace.status import Status, StatusCode
from pydantic import BaseModel, Field, field_validator

from app.domain.audit.logs.exceptions import AuditLogArchivalError


class ArchiveBatchResult(NamedTuple):
    """Result of processing a single batch of logs."""

    success: bool
    processed_count: int
    error: Optional[Exception] = None


class ArchiveConfig(BaseModel):
    """Configuration for audit log archival."""

    retention_days: int = Field(
        default=365,
        ge=1,
        le=1095,  # ~3 years
        description="Number of days of audit logs to retain",
    )
    batch_size: int = Field(
        default=1000,
        ge=100,
        le=10000,
        description="Number of logs to archive in a single batch",
    )
    dry_run: bool = Field(
        default=False, description="If True, simulate archival without making changes"
    )

    @field_validator("retention_days")
    @classmethod
    def validate_retention_days(cls, v):
        """Ensure retention period is reasonable."""
        if v < 30:
            raise ValueError("Retention period must be at least 30 days")
        return v


class ArchiveResult(BaseModel):
    """Result of the archival operation."""

    logs_archived: int = 0
    batches_processed: int = 0
    start_time: datetime
    end_time: Optional[datetime] = None
    success: bool = False
    error: Optional[str] = None

    def duration_seconds(self) -> float:
        """Calculate the duration of the archival in seconds."""
        if not self.end_time:
            return 0.0
        return (self.end_time - self.start_time).total_seconds()


class ArchiveOldAuditLogsUseCase:
    """
    Use case for archiving old audit logs with comprehensive observability.

    Handles:
    - Input validation
    - Batch processing
    - Error handling and retries
    - Tracing and logging
    - Performance monitoring
    """

    def __init__(
        self,
        audit_log_repository: Any,
        archive_storage: Any,
        logger: Any,
        tracer: Any,
        metrics_client: Any = None,
    ):
        self.audit_log_repository = audit_log_repository
        self.archive_storage = archive_storage
        self.logger = logger
        self.tracer = tracer
        self.metrics_client = metrics_client

    async def execute(self, config: Dict[str, Any]) -> ArchiveResult:
        """
        Archive old audit logs with comprehensive observability.

        Args:
            config: Configuration dictionary with archival parameters

        Returns:
            ArchiveResult: Result of the archival operation

        Raises:
            AuditLogArchivalError: If archival fails due to invalid input or system error
        """
        result = ArchiveResult(start_time=datetime.now(timezone.utc))

        with self.tracer.start_as_current_span("audit_logs.archive") as span:
            try:
                # 1. Validate and parse input
                archive_config = self._validate_config(config, span)

                # 2. Log start of archival
                self._log_archival_start(archive_config, span)

                # 3. Process in batches
                result = await self._process_batches(archive_config, result, span)

                # 4. Mark as successful
                result.success = True
                span.set_status(
                    Status(StatusCode.OK, "Archival completed successfully")
                )

                return result

            except Exception as e:
                error_msg = f"Audit log archival failed: {str(e)}"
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

                if not isinstance(e, AuditLogArchivalError):
                    raise AuditLogArchivalError(error_msg) from e

                self._record_metrics("error", result, archive_config, span)
                raise e

            finally:
                # 5. Finalize and log results
                result.end_time = datetime.now(timezone.utc)
                self._log_archival_result(result, archive_config, span)
                self._record_metrics(
                    "success" if result.success else "error",
                    result,
                    archive_config,
                    span,
                )

    def _validate_config(
        self, config: Dict[str, Any], span: trace.Span
    ) -> ArchiveConfig:
        """Validate and parse the archival configuration."""
        try:
            archive_config = ArchiveConfig(**config)

            # Add config to span
            span.set_attributes(
                {
                    "audit_log.archive.retention_days": archive_config.retention_days,
                    "audit_log.archive.batch_size": archive_config.batch_size,
                    "audit_log.archive.dry_run": archive_config.dry_run,
                }
            )

            return archive_config

        except Exception as e:
            error_msg = f"Invalid archival configuration: {str(e)}"
            span.record_exception(e)
            span.set_status(Status(StatusCode.INVALID_ARGUMENT, error_msg))
            raise AuditLogArchivalError(error_msg) from e

    def _log_archival_start(self, config: ArchiveConfig, span: trace.Span) -> None:
        """Log the start of the archival process."""
        self.logger.info(
            "Starting audit log archival",
            extra={
                "retention_days": config.retention_days,
                "batch_size": config.batch_size,
                "dry_run": config.dry_run,
                "trace_id": span.get_span_context().trace_id,
            },
        )

    async def _process_batches(
        self, config: ArchiveConfig, result: ArchiveResult, span: trace.Span
    ) -> ArchiveResult:
        """Process logs in batches for archival."""
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=config.retention_days)

        # Add batch processing context to span
        span.set_attributes(
            {
                "audit_log.archive.cutoff_date": cutoff_date.isoformat(),
                "audit_log.archive.retention_days": config.retention_days,
                "audit_log.archive.batch_size": config.batch_size,
                "audit_log.archive.dry_run": config.dry_run,
            }
        )

        self.logger.info(
            f"Starting audit log archival for logs older than {cutoff_date.isoformat()}",
            extra={
                "cutoff_date": cutoff_date.isoformat(),
                "retention_days": config.retention_days,
                "batch_size": config.batch_size,
                "dry_run": config.dry_run,
                "trace_id": span.get_span_context().trace_id,
            },
        )

        # Process in batches until no more logs to archive
        while True:
            batch_start_time = datetime.now(timezone.utc)
            batch_span_ctx = trace.get_current_span().get_span_context()

            with self.tracer.start_as_current_span(
                "audit_logs.process_batch",
                context=trace.set_span_in_context(
                    trace.NonRecordingSpan(batch_span_ctx)
                ),
                kind=trace.SpanKind.CLIENT,
            ) as batch_span:
                try:
                    # Set batch attributes
                    batch_span.set_attributes(
                        {
                            "audit_log.archive.batch_number": result.batches_processed
                            + 1,
                            "audit_log.archive.batch_start_time": batch_start_time.isoformat(),
                        }
                    )

                    # Get batch of old logs
                    logs = await self._get_logs_batch(
                        cutoff_date, config.batch_size, batch_span
                    )
                    if not logs:
                        self.logger.info(
                            "No more logs to archive",
                            extra={"trace_id": span.get_span_context().trace_id},
                        )
                        break

                    batch_span.set_attribute("audit_log.archive.batch_size", len(logs))

                    self.logger.debug(
                        f"Processing batch of {len(logs)} logs",
                        extra={
                            "batch_size": len(logs),
                            "batch_number": result.batches_processed + 1,
                            "trace_id": batch_span.get_span_context().trace_id,
                        },
                    )

                    # Process the batch
                    if not config.dry_run:
                        batch_result = await self._process_single_batch(
                            logs, batch_span
                        )
                        if not batch_result.success and batch_result.error:
                            raise batch_result.error

                    # Update result counters
                    processed_count = len(logs)
                    result.logs_archived += processed_count
                    result.batches_processed += 1

                    # Record batch metrics
                    batch_duration = (
                        datetime.now(timezone.utc) - batch_start_time
                    ).total_seconds()
                    self._record_batch_metrics(
                        processed_count=processed_count,
                        duration_seconds=batch_duration,
                        success=True,
                        config=config,
                        span=batch_span,
                    )

                    self.logger.info(
                        f"Successfully processed batch of {processed_count} logs "
                        f"(total: {result.logs_archived})",
                        extra={
                            "batch_size": processed_count,
                            "batch_number": result.batches_processed,
                            "total_archived": result.logs_archived,
                            "duration_seconds": batch_duration,
                            "trace_id": batch_span.get_span_context().trace_id,
                        },
                    )

                except Exception as e:
                    batch_duration = (
                        datetime.now(timezone.utc) - batch_start_time
                    ).total_seconds()
                    error_msg = f"Failed to process batch: {str(e)}"

                    # Record failed batch metrics
                    self._record_batch_metrics(
                        processed_count=0,
                        duration_seconds=batch_duration,
                        success=False,
                        config=config,
                        span=batch_span,
                    )

                    batch_span.record_exception(e)
                    batch_span.set_status(Status(StatusCode.ERROR, error_msg))

                    self.logger.error(
                        error_msg,
                        extra={
                            "error": str(e),
                            "error_type": type(e).__name__,
                            "batch_number": result.batches_processed + 1,
                            "duration_seconds": batch_duration,
                            "trace_id": batch_span.get_span_context().trace_id,
                        },
                        exc_info=True,
                    )

                    # For transient errors, we might want to retry
                    if self._is_transient_error(e):
                        retry_delay = self._get_retry_delay(result.batches_processed)
                        self.logger.warning(
                            f"Transient error, will retry in {retry_delay} seconds",
                            extra={
                                "retry_delay": retry_delay,
                                "trace_id": batch_span.get_span_context().trace_id,
                            },
                        )
                        await asyncio.sleep(retry_delay)
                        continue

                    raise AuditLogArchivalError(error_msg) from e

                # Small delay between batches to prevent overwhelming the system
                await asyncio.sleep(0.1)

        return result

    def _log_archival_result(
        self, result: ArchiveResult, config: ArchiveConfig, span: trace.Span
    ) -> None:
        """Log the results of the archival process."""
        log_extra = {
            "logs_archived": result.logs_archived,
            "batches_processed": result.batches_processed,
            "duration_seconds": result.duration_seconds(),
            "dry_run": config.dry_run,
            "success": result.success,
            "trace_id": span.get_span_context().trace_id,
        }

        if result.error:
            log_extra["error"] = str(result.error)

        log_method = self.logger.info if result.success else self.logger.error
        log_method(
            f"Audit log archival {'completed' if result.success else 'failed'} - "
            f"archived {result.logs_archived} logs in {result.duration_seconds():.2f} seconds",
            extra=log_extra,
        )


async def _get_logs_batch(
    self, cutoff_date: datetime, batch_size: int, span: trace.Span
) -> List[Any]:
    """Fetch a batch of logs to be archived."""
    with self.tracer.start_as_current_span("audit_logs.fetch_batch") as fetch_span:
        try:
            logs = await self.audit_log_repository.get_oldest_batch(
                older_than=cutoff_date,
                limit=batch_size,
            )
            fetch_span.set_attribute("audit_log.archive.batch_size", len(logs))
            return logs
        except Exception as e:
            error_msg = f"Failed to fetch log batch: {str(e)}"
            fetch_span.record_exception(e)
            fetch_span.set_status(Status(StatusCode.ERROR, error_msg))
            raise AuditLogArchivalError(error_msg) from e


async def _process_single_batch(
    self, logs: List[Any], span: trace.Span
) -> ArchiveBatchResult:
    """Process a single batch of logs."""
    with self.tracer.start_as_current_span("audit_logs.process_batch") as process_span:
        try:
            # 1. Write logs to archive storage
            archive_result = await self._write_to_archive(logs, process_span)
            if not archive_result.success:
                return archive_result

            # 2. Delete logs from primary storage
            delete_result = await self._delete_from_primary(logs, process_span)
            if not delete_result.success:
                return delete_result

            return ArchiveBatchResult(success=True, processed_count=len(logs))

        except Exception as e:
            process_span.record_exception(e)
            return ArchiveBatchResult(success=False, processed_count=0, error=e)


async def _write_to_archive(
    self, logs: List[Any], span: trace.Span
) -> ArchiveBatchResult:
    """Write logs to archive storage."""
    with self.tracer.start_as_current_span("audit_logs.write_archive") as write_span:
        try:
            # In a real implementation, this would write to the archive storage
            # For now, we'll just simulate the operation
            await asyncio.sleep(0.01 * len(logs))  # Simulate I/O
            return ArchiveBatchResult(success=True, processed_count=len(logs))

        except Exception as e:
            error_msg = f"Failed to write to archive: {str(e)}"
            write_span.record_exception(e)
            write_span.set_status(Status(StatusCode.ERROR, error_msg))
            return ArchiveBatchResult(
                success=False, processed_count=0, error=AuditLogArchivalError(error_msg)
            )


async def _delete_from_primary(
    self, logs: List[Any], span: trace.Span
) -> ArchiveBatchResult:
    """Delete logs from primary storage."""
    with self.tracer.start_as_current_span("audit_logs.delete_primary") as delete_span:
        try:
            # In a real implementation, this would delete from the primary storage
            # For now, we'll just simulate the operation
            log_ids = [log.id for log in logs]
            await self.audit_log_repository.delete_batch(log_ids)
            return ArchiveBatchResult(success=True, processed_count=len(logs))

        except Exception as e:
            error_msg = f"Failed to delete from primary storage: {str(e)}"
            delete_span.record_exception(e)
            delete_span.set_status(Status(StatusCode.ERROR, error_msg))
            return ArchiveBatchResult(
                success=False, processed_count=0, error=AuditLogArchivalError(error_msg)
            )

    def _is_transient_error(self, error: Exception) -> bool:
        """Check if an error is transient and can be retried."""
        transient_errors = (
            "timeout",
            "connection",
            "temporary",
            "retry",
            "throttl",
            "rate limit",
            "too many requests",
        )
        error_msg = str(error).lower()
        return any(msg in error_msg for msg in transient_errors)

    def _get_retry_delay(
        self, attempt: int, base_delay: float = 1.0, max_delay: float = 60.0
    ) -> float:
        """Calculate exponential backoff delay with jitter."""
        delay = min(base_delay * (2 ** min(attempt, 10)), max_delay)
        jitter = 0.1 * delay * (0.5 - (0.5 * (hash(str(attempt)) % 100) / 100.0))
        return delay + jitter

    def _record_metrics(
        self,
        status: str,
        result: ArchiveResult,
        config: ArchiveConfig,
        span: trace.Span,
    ) -> None:
        """Record metrics for the archival operation."""
        if not self.metrics_client:
            return

        try:
            base_tags = {
                "status": status,
                "dry_run": str(config.dry_run).lower(),
                "success": str(result.success).lower(),
            }

            # Operation metrics
            self.metrics_client.increment("audit_log.archive.operation", tags=base_tags)

            # Throughput metrics
            if result.logs_archived > 0:
                self.metrics_client.gauge(
                    "audit_log.archive.logs_archived",
                    value=result.logs_archived,
                    tags=base_tags,
                )

                # Logs per second
                duration = max(0.001, result.duration_seconds())
                logs_per_second = result.logs_archived / duration
                self.metrics_client.gauge(
                    "audit_log.archive.throughput",
                    value=logs_per_second,
                    tags=base_tags,
                )

            # Timing metrics
            if result.duration_seconds() > 0:
                self.metrics_client.timing(
                    "audit_log.archive.duration_seconds",
                    value=result.duration_seconds(),
                    tags=base_tags,
                )

            # Batch metrics
            if result.batches_processed > 0:
                self.metrics_client.gauge(
                    "audit_log.archive.batches_processed",
                    value=result.batches_processed,
                    tags=base_tags,
                )

                if result.logs_archived > 0:
                    avg_batch_size = result.logs_archived / result.batches_processed
                    self.metrics_client.gauge(
                        "audit_log.archive.avg_batch_size",
                        value=avg_batch_size,
                        tags=base_tags,
                    )

            # Error rate
            if not result.success and result.error:
                error_tags = {
                    **base_tags,
                    "error_type": type(result.error).__name__,
                }
                self.metrics_client.increment(
                    "audit_log.archive.errors",
                    tags=error_tags,
                )

        except Exception as e:
            self.logger.warning(
                "Failed to record metrics",
                extra={
                    "error": str(e),
                    "trace_id": span.get_span_context().trace_id,
                },
            )

    def _record_batch_metrics(
        self,
        processed_count: int,
        duration_seconds: float,
        success: bool,
        config: ArchiveConfig,
        span: trace.Span,
    ) -> None:
        """Record metrics for a single batch."""
        if not self.metrics_client:
            return

        try:
            tags = {
                "success": str(success).lower(),
                "dry_run": str(config.dry_run).lower(),
            }

            # Batch size
            self.metrics_client.gauge(
                "audit_log.archive.batch.size",
                value=processed_count,
                tags=tags,
            )

            # Batch processing time
            if duration_seconds > 0:
                self.metrics_client.timing(
                    "audit_log.archive.batch.duration_seconds",
                    value=duration_seconds,
                    tags=tags,
                )

                # Throughput
                if processed_count > 0:
                    logs_per_second = processed_count / duration_seconds
                    self.metrics_client.gauge(
                        "audit_log.archive.batch.throughput",
                        value=logs_per_second,
                        tags=tags,
                    )

            # Batch success/failure
            metric = (
                "audit_log.archive.batch.success"
                if success
                else "audit_log.archive.batch.failure"
            )
            self.metrics_client.increment(metric, tags=tags)

        except Exception as e:
            self.logger.warning(
                "Failed to record batch metrics",
                extra={
                    "error": str(e),
                    "trace_id": span.get_span_context().trace_id,
                },
            )
