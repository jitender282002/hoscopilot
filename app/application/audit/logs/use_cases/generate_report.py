"""Use case for generating audit reports."""
from __future__ import annotations

from typing import Any, Dict

import opentelemetry.trace as trace

tracer = trace.get_tracer(__name__)


class GenerateAuditReportUseCase:
    """Use case for generating audit reports."""

    def __init__(
        self,
        audit_log_repository: Any,
        logger: Any,
    ):
        self.audit_log_repository = audit_log_repository
        self.logger = logger

    async def execute(self, report_params: Dict[str, Any]) -> Dict[str, Any]:
        """Generate audit report."""
        with tracer.start_as_current_span("audit_logs.generate_report") as span:
            try:
                # Add params to span
                span.set_attribute(
                    "report_type", report_params.get("report_type", "general")
                )
                span.set_attribute("format", report_params.get("format", "json"))

                self.logger.info(
                    "Generating audit report",
                    extra={
                        "report_params": report_params,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                # In a real implementation, this would aggregate data
                report_data = await self.audit_log_repository.generate_report(
                    report_params
                )

                span.set_attribute("report_generated", True)
                span.set_status(trace.Status(trace.StatusCode.OK))

                self.logger.info(
                    "Audit report generated successfully",
                    extra={
                        "report_id": report_data.get("report_id"),
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return report_data

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to generate audit report: {str(e)}")
                raise
