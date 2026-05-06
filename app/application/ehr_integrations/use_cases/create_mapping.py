"""Use case for creating EHR data mapping."""
from __future__ import annotations

from typing import Any, Dict

import opentelemetry.trace as trace

from app.domain.ehr_integrations.entities import EHRDataMapping

tracer = trace.get_tracer(__name__)


class CreateEHRDataMappingUseCase:
    """Use case for creating a new EHR data mapping."""

    def __init__(
        self,
        ehr_mapping_repository: Any,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
    ):
        self.ehr_mapping_repository = ehr_mapping_repository
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger

    async def execute(self, mapping_data: Dict[str, Any]) -> EHRDataMapping:
        """Create a new EHR data mapping."""
        with tracer.start_as_current_span("ehr_mapping.create") as span:
            try:
                # Basic validation
                if "integration_id" not in mapping_data:
                    raise ValueError("Integration ID is required")

                span.set_attribute("integration_id", mapping_data["integration_id"])

                # Create entity
                mapping = EHRDataMapping(
                    integration_id=mapping_data["integration_id"],
                    source_field=mapping_data.get("source_field"),
                    target_field=mapping_data.get("target_field"),
                    transformation_rule=mapping_data.get("transformation_rule"),
                    is_active=mapping_data.get("is_active", True),
                    metadata=mapping_data.get("metadata", {}),
                )

                async with self.unit_of_work:
                    saved_mapping = await self.ehr_mapping_repository.create(mapping)


                    # Create domain event (Mapping creation is an Integration Update)
                    from app.domain.ehr_integrations.events import event_integration_updated
                    event = event_integration_updated(
                         integration_id=saved_mapping.integration_id,
                         actor_id="system", # TODO: pass actor
                         old_data={},
                         new_data={
                             "added_mapping_id": str(saved_mapping.id),
                             "source_field": saved_mapping.source_field,
                             "target_field": saved_mapping.target_field
                         }
                    )
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                span.set_status(trace.Status(trace.StatusCode.OK))
                self.logger.info(
                    f"Created EHR data mapping: {saved_mapping.id}",
                    extra={
                        "mapping_id": saved_mapping.id,
                        "integration_id": saved_mapping.integration_id,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return saved_mapping

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to create EHR data mapping: {str(e)}")
                raise
