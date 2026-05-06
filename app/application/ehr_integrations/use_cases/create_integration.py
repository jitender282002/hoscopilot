"""Use case for creating EHR integration."""
from __future__ import annotations

from typing import Any, Dict

import opentelemetry.trace as trace

from app.domain.ehr_integrations.entities import EHRIntegration
from app.domain.ehr_integrations.exceptions import EHRIntegrationNameRequiredError

tracer = trace.get_tracer(__name__)


class CreateEHRIntegrationUseCase:
    """Use case for creating a new EHR integration."""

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

    async def execute(self, integration_data: Dict[str, Any]) -> EHRIntegration:
        """Create a new EHR integration."""
        with tracer.start_as_current_span("ehr_integration.create") as span:
            try:
                # Basic validation
                if "name" not in integration_data:
                    raise EHRIntegrationNameRequiredError()

                span.set_attribute("integration_name", integration_data["name"])

                # Create entity
                integration = EHRIntegration(
                    name=integration_data["name"],
                    provider=integration_data.get("provider"),
                    base_url=integration_data.get("base_url"),
                    auth_config=integration_data.get("auth_config", {}),
                    is_active=integration_data.get("is_active", True),
                    metadata=integration_data.get("metadata", {}),
                )

                async with self.unit_of_work:
                    saved_integration = await self.ehr_integration_repository.create(
                        integration
                    )

                    # Audit log
                    # Audit log via domain event
                    from app.domain.ehr_integrations.events import event_integration_created
                    event = event_integration_created(
                        integration_id=str(saved_integration.id),
                        organization_id=saved_integration.organization_id,
                        provider=saved_integration.provider,
                        actor_id="system",  # Default to system if no actor provided
                        data=integration_data
                    )
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                span.set_status(trace.Status(trace.StatusCode.OK))
                self.logger.info(
                    f"Created EHR integration: {saved_integration.name}",
                    extra={
                        "integration_id": saved_integration.id,
                        "name": saved_integration.name,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return saved_integration

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to create EHR integration: {str(e)}")
                raise
