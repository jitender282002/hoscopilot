"""Use case for retrieving EHR data mappings."""
from __future__ import annotations

from typing import Any, List, Optional

import opentelemetry.trace as trace

from app.domain.ehr_integrations.entities import EHRDataMapping

tracer = trace.get_tracer(__name__)


class GetEHRDataMappingsUseCase:
    """Use case for retrieving EHR data mappings."""

    def __init__(
        self,
        ehr_mapping_repository: Any,
        logger: Any,
    ):
        self.ehr_mapping_repository = ehr_mapping_repository
        self.logger = logger

    async def execute(
        self, integration_id: Optional[str] = None, limit: int = 100, offset: int = 0
    ) -> List[EHRDataMapping]:
        """Retrieve EHR data mappings."""
        with tracer.start_as_current_span("ehr_mapping.list") as span:
            span.set_attribute("limit", limit)
            span.set_attribute("offset", offset)
            if integration_id:
                span.set_attribute("integration_id", integration_id)

            try:
                mappings = await self.ehr_mapping_repository.list_mappings(
                    integration_id=integration_id, limit=limit, offset=offset
                )

                span.set_attribute("result_count", len(mappings))
                span.set_status(trace.Status(trace.StatusCode.OK))

                return mappings

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to retrieve EHR data mappings: {str(e)}")
                raise
