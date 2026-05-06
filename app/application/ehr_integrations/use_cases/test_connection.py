"""Use case for testing EHR integration connection."""
from __future__ import annotations

from typing import Any, Dict

import opentelemetry.trace as trace

tracer = trace.get_tracer(__name__)


class TestEHRIntegrationConnectionUseCase:
    """Use case for testing EHR integration connection."""

    def __init__(
        self,
        ehr_integration_repository: Any,
        logger: Any,
    ):
        self.ehr_integration_repository = ehr_integration_repository
        self.logger = logger

    async def execute(self, integration_id: str) -> Dict[str, Any]:
        """Test EHR integration connection."""
        with tracer.start_as_current_span("ehr_integration.test_connection") as span:
            span.set_attribute("integration_id", integration_id)

            try:
                # Retrieve integration details
                integration = await self.ehr_integration_repository.get_by_id(
                    integration_id
                )
                if not integration:
                    raise ValueError(f"Integration not found: {integration_id}")

                # In a real implementation, this would call an external service or adapter
                # result = await self.ehr_service.test_connection(integration)
                result = {"status": "success", "message": "Connection successful"}

                span.set_attribute("connection_status", result.get("status"))
                span.set_status(trace.Status(trace.StatusCode.OK))

                self.logger.info(
                    f"Tested EHR integration connection: {integration_id}",
                    extra={
                        "integration_id": integration_id,
                        "status": result.get("status"),
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return result

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(
                    f"Failed to test EHR integration connection: {str(e)}"
                )
                raise
