"""Use case for deleting EHR data mapping."""
from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

tracer = trace.get_tracer(__name__)


class DeleteEHRDataMappingUseCase:
    """Use case for deleting an EHR data mapping."""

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

    async def execute(self, mapping_id: str) -> bool:
        """Delete an EHR data mapping."""
        with tracer.start_as_current_span("ehr_mapping.delete") as span:
            span.set_attribute("mapping_id", mapping_id)

            try:
                async with self.unit_of_work:
                    # Check if exists
                    mapping = await self.ehr_mapping_repository.get_by_id(mapping_id)
                    if not mapping:
                        self.logger.warning(f"Mapping not found: {mapping_id}")
                        return False

                    await self.ehr_mapping_repository.delete(mapping_id)

                    # Create domain event
                    from app.domain.ehr_integrations.events import event_integration_updated
                    event = event_integration_updated(
                         integration_id=mapping.integration_id,
                         actor_id="system",
                         old_data={"deleted_mapping_id": mapping_id},
                         new_data={"action": "delete_mapping"}
                    )
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self.logger.info(
                        f"Deleted EHR data mapping: {mapping_id}",
                        extra={
                            "mapping_id": mapping_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    return True

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to delete EHR data mapping: {str(e)}")
                raise
