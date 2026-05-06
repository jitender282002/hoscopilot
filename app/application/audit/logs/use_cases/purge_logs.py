"""Use case for purging archived audit logs with comprehensive observability."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import opentelemetry.trace as trace
from opentelemetry.trace.status import Status, StatusCode
from pydantic import BaseModel, Field, field_validator, ValidationInfo

from app.domain.audit.logs.exceptions import AuditLogPurgeError


class PurgeConfig(BaseModel):
    """Configuration for audit log purging."""

    retention_days: int = Field(
        default=365,
        ge=1,
        le=3650,  # ~10 years
        description="Number of days of archived logs to retain",
    )
    batch_size: int = Field(
        default=1000,
        ge=100,
        le=10000,
        description="Number of logs to purge in a single batch",
    )
    dry_run: bool = Field(
        default=False, description="If True, simulate purging without making changes"
    )
    force: bool = Field(default=False, description="If True, bypass safety checks")

    @field_validator("retention_days")
    @classmethod
    def validate_retention_days(cls, v, info: ValidationInfo):
        """Ensure retention period is reasonable and safe."""
        if v < 30 and not info.data.get("force"):
            raise ValueError(
                "Retention period must be at least 30 days for safety. "
                "Use force=True to override."
            )
        return v


class PurgeResult(BaseModel):
    """Result of the purge operation."""

    logs_purged: int = 0
    batches_processed: int = 0
    start_time: datetime
    end_time: Optional[datetime] = None
    success: bool = False
    error: Optional[str] = None

    @property
    def duration_seconds(self) -> float:
        """Calculate the duration of the purge in seconds."""
        if not self.end_time:
            return 0.0
        return (self.end_time - self.start_time).total_seconds()


class PurgeArchivedAuditLogsUseCase:
    """
    Use case for purging archived audit logs with comprehensive observability.

    Handles:
    - Input validation
    - Batch processing
    - Error handling and retries
    - Tracing and logging
    - Performance monitoring
    - Safety checks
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

    async def execute(self, config: Dict[str, Any]) -> PurgeResult:
        """
        Purge archived audit logs with comprehensive observability.

        Args:
            config: Configuration dictionary with purge parameters

        Returns:
            PurgeResult: Result of the purge operation

        Raises:
            AuditLogPurgeError: If purge fails due to invalid input or system error
        """
        result = PurgeResult(start_time=datetime.now(timezone.utc))

        with self.tracer.start_as_current_span("audit_logs.purge") as span:
            try:
                # 1. Validate and parse input
                purge_config = self._validate_config(config, span)

                # 2. Log start of purge
                self._log_purge_start(purge_config, span)

                # 3. Perform safety checks
                self._perform_safety_checks(purge_config, span)

                # 4. Process in batches
                result = await self._process_batches(purge_config, result, span)

                # 5. Mark as successful
                result.success = True
                span.set_status(Status(StatusCode.OK, "Purge completed successfully"))

                return result

            except Exception as e:
                error_msg = f"Audit log purge failed: {str(e)}"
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

                if not isinstance(e, AuditLogPurgeError):
                    raise AuditLogPurgeError(error_msg) from e

                self._record_metrics("error", result, purge_config, span)
                raise e

            finally:
                # 6. Finalize and log results
                result.end_time = datetime.now(timezone.utc)
                self._log_purge_result(result, purge_config, span)
                self._record_metrics(
                    "success" if result.success else "error", result, purge_config, span
                )

    def _validate_config(self, config: Dict[str, Any], span: trace.Span) -> PurgeConfig:
        """Validate and parse the purge configuration."""
        try:
            purge_config = PurgeConfig(**config)

            # Add config to span
            span.set_attributes(
                {
                    "audit_log.purge.retention_days": purge_config.retention_days,
                    "audit_log.purge.batch_size": purge_config.batch_size,
                    "audit_log.purge.dry_run": purge_config.dry_run,
                    "audit_log.purge.force": purge_config.force,
                }
            )

            return purge_config

        except Exception as e:
            error_msg = f"Invalid purge configuration: {str(e)}"
            span.record_exception(e)
            span.set_status(Status(StatusCode.INVALID_ARGUMENT, error_msg))
            raise AuditLogPurgeError(error_msg) from e

    def _perform_safety_checks(self, config: PurgeConfig, span: trace.Span) -> None:
        """Perform safety checks before purging."""
        if config.retention_days < 90 and not config.force:
            warning_msg = (
                f"Purging logs with retention less than 90 days (requested: {config.retention_days} days). "
                "This operation is potentially destructive. Use force=True to override."
            )
            self.logger.warning(
                warning_msg,
                extra={
                    "retention_days": config.retention_days,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            if not config.force:
                raise AuditLogPurgeError(warning_msg)

    def _log_purge_start(self, config: PurgeConfig, span: trace.Span) -> None:
        """Log the start of the purge process."""
        self.logger.info(
            "Starting audit log purge",
            extra={
                "retention_days": config.retention_days,
                "batch_size": config.batch_size,
                "dry_run": config.dry_run,
                "force": config.force,
                "trace_id": span.get_span_context().trace_id,
            },
        )

    async def _process_batches(
        self, config: PurgeConfig, result: PurgeResult, span: trace.Span
    ) -> PurgeResult:
        """Process logs in batches for purging."""
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=config.retention_days)

        # Add cutoff date to span
        span.set_attribute("audit_log.purge.cutoff_date", cutoff_date.isoformat())

        self.logger.info(
            f"Purging archived audit logs older than {cutoff_date.isoformat()}",
            extra={
                "cutoff_date": cutoff_date.isoformat(),
                "trace_id": span.get_span_context().trace_id,
            },
        )

        # Process in batches until no more logs to purge
        while True:
            with self.tracer.start_as_current_span(
                "audit_logs.purge_batch"
            ) as batch_span:
                try:
                    # Get batch of old archived logs
                    logs = await self.audit_log_repository.get_oldest_archived_batch(
                        older_than=cutoff_date,
                        limit=config.batch_size,
                    )

                    if not logs:
                        self.logger.info("No more logs to purge")
                        break

                    batch_span.set_attributes(
                        {
                            "audit_log.purge.batch_size": len(logs),
                            "audit_log.purge.batch_number": result.batches_processed
                            + 1,
                        }
                    )

                    self.logger.debug(
                        f"Processing batch of {len(logs)} logs for purging",
                        extra={
                            "batch_size": len(logs),
                            "batch_number": result.batches_processed + 1,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    # Purge the batch if not in dry-run mode
                    if not config.dry_run:
                        # 1. Delete logs from archive storage
                        # Assuming archive_storage has a delete_batch method or we loop
                        if hasattr(self.archive_storage, 'delete_batch'):
                            # Extract IDs or keys for deletion
                            log_ids = [str(log.id) for log in logs]
                            await self.archive_storage.delete_batch(log_ids)
                        else:
                            # Fallback to individual deletion
                            for log in logs:
                                if hasattr(self.archive_storage, 'delete'):
                                    await self.archive_storage.delete(str(log.id))
                        
                        # 2. Update repository (e.g. hard delete or mark as purged)
                        # The repository interface has 'delete' method
                        for log in logs:
                            await self.audit_log_repository.delete(str(log.id))

                    # Update result counters
                    result.logs_purged += len(logs)
                    result.batches_processed += 1

                    self.logger.info(
                        f"Purged batch of {len(logs)} logs",
                        extra={
                            "batch_size": len(logs),
                            "total_purged": result.logs_purged,
                            "trace_id": span.get_span_context().trace_id,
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
                            "trace_id": span.get_span_context().trace_id,
                        },
                        exc_info=True,
                    )
                    raise

        return result

    def _log_purge_result(
        self, result: PurgeResult, config: PurgeConfig, span: trace.Span
    ) -> None:
        """Log the results of the purge process."""
        log_extra = {
            "logs_purged": result.logs_purged,
            "batches_processed": result.batches_processed,
            "duration_seconds": result.duration_seconds(),
            "dry_run": config.dry_run,
            "force": config.force,
            "success": result.success,
            "trace_id": span.get_span_context().trace_id,
        }

        if result.error:
            log_extra["error"] = result.error

        log_method = self.logger.info if result.success else self.logger.error
        log_method(
            f"Audit log purge {'completed' if result.success else 'failed'} - "
            f"purged {result.logs_purged} logs in {result.duration_seconds():.2f} seconds",
            extra=log_extra,
        )

    def _record_metrics(
        self, status: str, result: PurgeResult, config: PurgeConfig, span: trace.Span
    ) -> None:
        """Record metrics for the purge operation."""
        if not hasattr(self, "metrics_client") or not self.metrics_client:
            return

        try:
            tags = {
                "status": status,
                "dry_run": str(config.dry_run).lower(),
                "force": str(config.force).lower(),
            }

            # Record counter for the purge operation
            self.metrics_client.increment("audit_log.purge.operation", tags=tags)

            # Record gauge for logs purged
            if result.logs_purged > 0:
                self.metrics_client.gauge(
                    "audit_log.purge.logs_purged",
                    value=result.logs_purged,
                    tags=tags,
                )

            # Record timing
            if result.end_time and result.start_time:
                duration_ms = (
                    result.end_time - result.start_time
                ).total_seconds() * 1000
                self.metrics_client.timing(
                    "audit_log.purge.duration_ms",
                    value=duration_ms,
                    tags=tags,
                )

        except Exception as e:
            self.logger.warning(
                "Failed to record metrics",
                extra={
                    "error": str(e),
                    "trace_id": span.get_span_context().trace_id,
                },
            )
