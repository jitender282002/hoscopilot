"""Use case for getting audit log statistics."""
from __future__ import annotations

from typing import Any, Dict

import opentelemetry.trace as trace

tracer = trace.get_tracer(__name__)


class GetAuditLogStatisticsUseCase:
    """Use case for getting audit log statistics."""

    def __init__(
        self,
        audit_log_repository: Any,
        logger: Any,
    ):
        self.audit_log_repository = audit_log_repository
        self.logger = logger

    async def execute(self, stats_params: Dict[str, Any]) -> Dict[str, Any]:
        """Get audit log statistics."""
        with tracer.start_as_current_span("audit_logs.statistics") as span:
            try:
                # Add params to span
                span.set_attribute("params", str(stats_params))

                # Retrieve statistics from repository
                stats = await self.audit_log_repository.get_statistics(**stats_params)

                span.set_attribute("result_count", len(stats))
                span.set_status(trace.Status(trace.StatusCode.OK))

                self.logger.info(
                    "Retrieved audit log statistics",
                    extra={
                        "params": stats_params,
                        "result_count": len(stats),
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return stats

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to get audit log statistics: {str(e)}")
                raise
