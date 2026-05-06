"""Use case for updating EHR integration."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

import opentelemetry.trace as trace

from app.domain.ehr_integrations.entities import EHRIntegration

tracer = trace.get_tracer(__name__)


class UpdateEHRIntegrationUseCase:
    """Use case for updating an EHR integration."""

    def __init__(
        self,
        ehr_integration_repository: Any,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
    ):
        self.ehr_integration_repository = ehr_integration_repository
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger

    async def execute(
        self, integration_id: str, update_data: Dict[str, Any]
    ) -> Optional[EHRIntegration]:
        """Update an EHR integration."""
        with tracer.start_as_current_span("ehr_integration.update") as span:
            span.set_attribute("integration_id", integration_id)

            try:
                async with self.unit_of_work:
                    integration = await self.ehr_integration_repository.get_by_id(
                        integration_id
                    )
                    if not integration:
                        self.logger.warning(
                            f"Integration not found for update: {integration_id}"
                        )
                        return None

                    # Update fields
                    for key, value in update_data.items():
                        if hasattr(integration, key):
                            setattr(integration, key, value)

                    integration.updated_at = datetime.now(timezone.utc)

                    updated_integration = await self.ehr_integration_repository.update(
                        integration
                    )

                    # Audit log
                    # Audit log via domain event
                    from app.domain.ehr_integrations.events import event_integration_updated
                    event = event_integration_updated(
                        integration_id=integration_id,
                        actor_id="system",
                        old_data=integration.to_dict() if hasattr(integration, "to_dict") else integration.__dict__,
                        new_data=update_data
                    )
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self.logger.info(
                        f"Updated EHR integration: {integration_id}",
                        extra={
                            "integration_id": integration_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return updated_integration

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to update EHR integration: {str(e)}")
                raise
