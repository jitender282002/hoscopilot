"""Use case for exporting audit logs with comprehensive observability."""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Union

import opentelemetry.trace as trace
from opentelemetry.trace.status import Status, StatusCode
from pydantic import BaseModel, Field, conint, conlist, field_validator, ValidationInfo

from app.domain.audit.logs.entities import AuditLog
from app.domain.audit.logs.exceptions import AuditLogExportError


class ExportFormat(str, Enum):
    """Supported export formats."""

    CSV = "csv"
    JSON = "json"


class ExportAuditLogsDTO(BaseModel):
    """Data transfer object for export parameters."""

    start_date: Optional[datetime] = Field(
        None, description="Start date for filtering logs (inclusive)"
    )
    end_date: Optional[datetime] = Field(
        None, description="End date for filtering logs (inclusive)"
    )
    action: Optional[str] = Field(None, description="Filter logs by action type")
    target_type: Optional[str] = Field(None, description="Filter logs by target type")
    target_id: Optional[str] = Field(None, description="Filter logs by target ID")
    actor_id: Optional[str] = Field(None, description="Filter logs by actor ID")
    format: ExportFormat = Field(
        ExportFormat.CSV, description="Export format (csv or json)"
    )
    limit: conint(ge=1, le=10000) = Field(
        1000, description="Maximum number of records to export (1-10000)"
    )
    fields: conlist(str, min_length=1) = Field(
        default_factory=lambda: [
            "timestamp",
            "action",
            "target_type",
            "target_id",
            "actor_id",
            "status",
            "ip_address",
        ],
        description="List of fields to include in the export",
    )

    @field_validator("end_date")
    @classmethod
    def validate_date_range(cls, v, info: ValidationInfo):
        """Validate that end_date is after start_date if both are provided."""
        if "start_date" in info.data and info.data["start_date"] and v:
            if v < info.data["start_date"]:
                raise ValueError("end_date must be after start_date")
        return v

    @field_validator("fields")
    @classmethod
    def validate_fields(cls, v):
        """Ensure only valid fields are included."""
        valid_fields = {
            "id",
            "timestamp",
            "action",
            "target_type",
            "target_id",
            "actor_id",
            "status",
            "ip_address",
            "user_agent",
            "metadata",
        }

        invalid_fields = set(v) - valid_fields
        if invalid_fields:
            raise ValueError(f"Invalid fields: {', '.join(invalid_fields)}")
        return v


class ExportResult(BaseModel):
    """Result of the export operation."""

    content: Union[bytes, str]
    content_type: str
    filename: str
    record_count: int
    format: ExportFormat
    start_time: datetime
    end_time: Optional[datetime] = None

    @property
    def duration_seconds(self) -> float:
        """Calculate the duration of the export in seconds."""
        if not self.end_time:
            return 0.0
        return (self.end_time - self.start_time).total_seconds()


class ExportAuditLogsUseCase:
    """
    Use case for exporting audit logs with comprehensive observability.

    Handles:
    - Input validation
    - Data filtering and formatting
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

    async def execute(self, export_params: Dict[str, Any]) -> ExportResult:
        """
        Export audit logs with comprehensive observability.

        Args:
            export_params: Dictionary containing export parameters

        Returns:
            ExportResult: Result containing the exported data and metadata

        Raises:
            AuditLogExportError: If export fails due to invalid input or system error
        """
        result = ExportResult(
            content=b"",
            content_type="",
            filename="",
            record_count=0,
            format=ExportFormat.CSV,
            start_time=datetime.now(timezone.utc),
        )

        with self.tracer.start_as_current_span("audit_logs.export") as span:
            try:
                # 1. Validate and parse input
                export_dto = self._validate_export_params(export_params, span)
                result.format = export_dto.format

                # 2. Log start of export
                self._log_export_start(export_dto, span)

                # 3. Fetch logs based on filters
                logs = await self._fetch_logs(export_dto, span)
                result.record_count = len(logs)

                # 4. Format the export
                result = await self._format_export(logs, export_dto, result, span)

                # 5. Log completion
                span.set_status(Status(StatusCode.OK, "Export completed successfully"))

                return result

            except Exception as e:
                error_msg = f"Audit log export failed: {str(e)}"
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, error_msg))

                self.logger.error(
                    error_msg,
                    extra={
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "trace_id": span.get_span_context().trace_id,
                    },
                    exc_info=True,
                )

                if not isinstance(e, AuditLogExportError):
                    raise AuditLogExportError(error_msg) from e

                self._record_metrics("error", result, span)
                raise

            finally:
                # 6. Finalize and log results
                result.end_time = datetime.now(timezone.utc)
                self._log_export_result(result, span)
                self._record_metrics(
                    "success" if not hasattr(result, "error") else "error", result, span
                )

    def _validate_export_params(
        self, params: Dict[str, Any], span: trace.Span
    ) -> ExportAuditLogsDTO:
        """Validate and parse export parameters."""
        try:
            export_dto = ExportAuditLogsDTO(**params)

            # Add params to span
            span_attrs = {
                "audit_log.export.format": export_dto.format,
                "audit_log.export.limit": export_dto.limit,
                "audit_log.export.field_count": len(export_dto.fields),
            }

            if export_dto.start_date:
                span_attrs[
                    "audit_log.export.start_date"
                ] = export_dto.start_date.isoformat()
            if export_dto.end_date:
                span_attrs[
                    "audit_log.export.end_date"
                ] = export_dto.end_date.isoformat()
            if export_dto.action:
                span_attrs["audit_log.export.action"] = export_dto.action
            if export_dto.target_type:
                span_attrs["audit_log.export.target_type"] = export_dto.target_type

            span.set_attributes(span_attrs)

            return export_dto

        except Exception as e:
            error_msg = f"Invalid export parameters: {str(e)}"
            span.record_exception(e)
            span.set_status(Status(StatusCode.INVALID_ARGUMENT, error_msg))
            raise AuditLogExportError(error_msg) from e

    def _log_export_start(
        self, export_dto: ExportAuditLogsDTO, span: trace.Span
    ) -> None:
        """Log the start of the export process."""
        self.logger.info(
            "Starting audit log export",
            extra={
                "format": export_dto.format,
                "limit": export_dto.limit,
                "start_date": export_dto.start_date.isoformat()
                if export_dto.start_date
                else None,
                "end_date": export_dto.end_date.isoformat()
                if export_dto.end_date
                else None,
                "trace_id": span.get_span_context().trace_id,
            },
        )

    async def _fetch_logs(
        self, export_dto: ExportAuditLogsDTO, span: trace.Span
    ) -> List[AuditLog]:
        """Fetch logs based on the provided filters."""
        with self.tracer.start_as_current_span("audit_logs.export_fetch"):
            try:
                # In a real implementation, this would use the repository to fetch logs
                # based on the provided filters
                logs = await self.audit_log_repository.search(
                    start_date=export_dto.start_date,
                    end_date=export_dto.end_date,
                    action=export_dto.action,
                    target_type=export_dto.target_type,
                    target_id=export_dto.target_id,
                    actor_id=export_dto.actor_id,
                    limit=export_dto.limit,
                )

                self.logger.debug(
                    f"Fetched {len(logs)} logs for export",
                    extra={
                        "log_count": len(logs),
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return logs

            except Exception as e:
                error_msg = f"Failed to fetch logs for export: {str(e)}"
                span.record_exception(e)
                raise AuditLogExportError(error_msg) from e

    async def _format_export(
        self,
        logs: List[AuditLog],
        export_dto: ExportAuditLogsDTO,
        result: ExportResult,
        span: trace.Span,
    ) -> ExportResult:
        """Format the logs according to the requested format."""
        with self.tracer.start_as_current_span(
            f"audit_logs.export_format.{export_dto.format}"
        ) as format_span:
            try:
                if export_dto.format == ExportFormat.CSV:
                    return await self._format_csv(logs, export_dto, result, format_span)
                elif export_dto.format == ExportFormat.JSON:
                    return await self._format_json(
                        logs, export_dto, result, format_span
                    )
                else:
                    raise ValueError(f"Unsupported export format: {export_dto.format}")
            except Exception as e:
                error_msg = f"Failed to format export: {str(e)}"
                format_span.record_exception(e)
                raise AuditLogExportError(error_msg) from e

    async def _format_csv(
        self,
        logs: List[AuditLog],
        export_dto: ExportAuditLogsDTO,
        result: ExportResult,
        span: trace.Span,
    ) -> ExportResult:
        """Format logs as CSV."""
        output = io.StringIO()
        writer = csv.DictWriter(
            output, fieldnames=export_dto.fields, quoting=csv.QUOTE_NONNUMERIC
        )

        # Write header
        writer.writeheader()

        # Write rows
        for log in logs:
            row = {
                field: self._get_log_field(log, field) for field in export_dto.fields
            }
            writer.writerow(row)

        result.content = output.getvalue().encode("utf-8")
        result.content_type = "text/csv"
        result.filename = (
            f"audit_logs_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
        )

        span.set_attribute("audit_log.export.csv.bytes", len(result.content))

        return result

    async def _format_json(
        self,
        logs: List[AuditLog],
        export_dto: ExportAuditLogsDTO,
        result: ExportResult,
        span: trace.Span,
    ) -> ExportResult:
        """Format logs as JSON."""
        data = [
            {
                field: self._get_log_field(log, field)
                for field in export_dto.fields
                for log in logs
            }
        ]

        result.content = json.dumps(data, indent=2, default=str).encode("utf-8")
        result.content_type = "application/json"
        result.filename = (
            f"audit_logs_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
        )

        span.set_attribute("audit_log.export.json.bytes", len(result.content))

        return result

    def _get_log_field(self, log: AuditLog, field: str) -> Any:
        """Get a field value from an AuditLog instance."""
        if hasattr(log, field):
            return getattr(log, field)
        return None

    def _log_export_result(self, result: ExportResult, span: trace.Span) -> None:
        """Log the results of the export process."""
        log_extra = {
            "format": result.format,
            "record_count": result.record_count,
            "duration_seconds": result.duration_seconds,
            "filename": result.filename,
            "content_type": result.content_type,
            "content_length": len(result.content)
            if isinstance(result.content, bytes)
            else 0,
            "trace_id": span.get_span_context().trace_id,
        }

        if hasattr(result, "error"):
            log_extra["error"] = result.error

        log_method = (
            self.logger.info if not hasattr(result, "error") else self.logger.error
        )
        log_method(
            f"Audit log export {'completed' if not hasattr(result, 'error') else 'failed'} - "
            f"exported {result.record_count} records in {result.duration_seconds:.2f} seconds",
            extra=log_extra,
        )

    def _record_metrics(
        self, status: str, result: ExportResult, span: trace.Span
    ) -> None:
        """Record metrics for the export operation."""
        if not hasattr(self, "metrics_client") or not self.metrics_client:
            return

        try:
            tags = {
                "status": status,
                "format": result.format,
            }

            # Record counter for the export operation
            self.metrics_client.increment("audit_log.export.operation", tags=tags)

            # Record gauge for records exported
            if result.record_count > 0:
                self.metrics_client.gauge(
                    "audit_log.export.records",
                    value=result.record_count,
                    tags=tags,
                )

            # Record timing
            if hasattr(result, "end_time") and hasattr(result, "start_time"):
                duration_ms = result.duration_seconds * 1000
                self.metrics_client.timing(
                    "audit_log.export.duration_ms",
                    value=duration_ms,
                    tags=tags,
                )

            # Record size if available
            if hasattr(result, "content") and isinstance(result.content, (bytes, str)):
                size = len(result.content)
                self.metrics_client.gauge(
                    "audit_log.export.size_bytes",
                    value=size,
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
