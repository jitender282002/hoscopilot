"""Use case for retrieving EHR integration."""
from __future__ import annotations

from typing import Any, Optional

import opentelemetry.trace as trace

from app.domain.ehr_integrations.entities import EHRIntegration

tracer = trace.get_tracer(__name__)


class GetEHRIntegrationUseCase:
    """Use case for retrieving an EHR integration by ID."""

    def __init__(
        self,
        ehr_integration_repository: Any,
        logger: Any,
    ):
        self.ehr_integration_repository = ehr_integration_repository
        self.logger = logger

    async def execute(self, integration_id: str) -> Optional[EHRIntegration]:
        """Retrieve an EHR integration by ID."""
        with tracer.start_as_current_span("ehr_integration.get") as span:
            span.set_attribute("integration_id", integration_id)

            try:
                integration = await self.ehr_integration_repository.get_by_id(
                    integration_id
                )

                if not integration:
                    span.set_attribute("found", False)
                    self.logger.info(f"EHR integration not found: {integration_id}")
                    return None

                span.set_attribute("found", True)
                span.set_status(trace.Status(trace.StatusCode.OK))

                return integration

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to retrieve EHR integration: {str(e)}")
                raise
