"""Use case for deleting EHR integration."""
from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

tracer = trace.get_tracer(__name__)


class DeleteEHRIntegrationUseCase:
    """Use case for deleting an EHR integration."""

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

    async def execute(self, integration_id: str) -> bool:
        """Delete an EHR integration."""
        with tracer.start_as_current_span("ehr_integration.delete") as span:
            span.set_attribute("integration_id", integration_id)

            try:
                async with self.unit_of_work:
                    # Check if exists
                    integration = await self.ehr_integration_repository.get_by_id(
                        integration_id
                    )
                    if not integration:
                        self.logger.warning(f"Integration not found: {integration_id}")
                        return False

                    await self.ehr_integration_repository.delete(integration_id)


                    # Create domain event
                    from app.domain.ehr_integrations.events import event_integration_deleted
                    event = event_integration_deleted(
                        integration_id=integration_id,
                        actor_id="system", # TODO: pass actor from controller
                        deleted_data={
                            "name": integration.name,
                            "provider": integration.provider,
                        }
                    )
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self.logger.info(
                        f"Deleted EHR integration: {integration_id}",
                        extra={
                            "integration_id": integration_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    return True

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to delete EHR integration: {str(e)}")
                raise
