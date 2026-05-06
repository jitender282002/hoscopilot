"""Use case for updating EHR data mapping."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

import opentelemetry.trace as trace

from app.domain.ehr_integrations.entities import EHRDataMapping

tracer = trace.get_tracer(__name__)


class UpdateEHRDataMappingUseCase:
    """Use case for updating an EHR data mapping."""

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

    async def execute(
        self, mapping_id: str, update_data: Dict[str, Any]
    ) -> Optional[EHRDataMapping]:
        """Update an EHR data mapping."""
        with tracer.start_as_current_span("ehr_mapping.update") as span:
            span.set_attribute("mapping_id", mapping_id)

            try:
                async with self.unit_of_work:
                    mapping = await self.ehr_mapping_repository.get_by_id(mapping_id)
                    if not mapping:
                        self.logger.warning(
                            f"Mapping not found for update: {mapping_id}"
                        )
                        return None

                    # Update fields
                    for key, value in update_data.items():
                        if hasattr(mapping, key):
                            setattr(mapping, key, value)

                    mapping.updated_at = datetime.now(timezone.utc)

                    updated_mapping = await self.ehr_mapping_repository.update(mapping)


                    # Create domain event
                    from app.domain.ehr_integrations.events import event_integration_updated
                    event = event_integration_updated(
                         integration_id=updated_mapping.integration_id,
                         actor_id="system",
                         old_data={}, # Optimization: fetch old data if needed or just log update
                         new_data={
                             "updated_mapping_id": str(updated_mapping.id),
                             "updates": list(update_data.keys())
                         }
                    )
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self.logger.info(
                        f"Updated EHR data mapping: {mapping_id}",
                        extra={
                            "mapping_id": mapping_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return updated_mapping

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to update EHR data mapping: {str(e)}")
                raise
