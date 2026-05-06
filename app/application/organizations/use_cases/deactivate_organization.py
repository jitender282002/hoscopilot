from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.organizations.dto.request import DeactivateOrganizationDTO
from app.application.organizations.dto.response.base import OrganizationResponseDTO
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.organizations.interfaces import OrganizationRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class DeactivateOrganization:
    """
    Use case to deactivate an organization.

    Domain-driven approach:
    ✓ authorization
    ✓ load entity → call domain mutation (deactivate())
    ✓ persist changes + domain events
    ✓ commit transaction
    ✓ return DTO

    Supported transitions:
    - ACTIVE -> INACTIVE
    """

    def __init__(
        self,
        repository: OrganizationRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
        audit_logger: Any,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, request: DeactivateOrganizationDTO, organization_id: int, actor_id: int
    ) -> OrganizationResponseDTO:
        """Deactivate an organization by ID."""
        with tracer.start_as_current_span("organizations.deactivate") as span:
            span.set_attribute("organization_id", organization_id)
            span.set_attribute("actor_id", actor_id)

            self._logger.info(
                "Deactivating organization...",
                extra={
                    "organization_id": organization_id,
                    "actor_id": actor_id,
                    "reason": request.reason,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    # Load organization (using any_status to ensure we can find it)
                    org = await self._repository.get_by_id_any_status(organization_id)
                    if not org:
                        from app.domain.organizations.exceptions import (
                            OrganizationNotFoundError,
                        )

                        span.set_status(
                            trace.Status(
                                trace.StatusCode.ERROR, "Organization not found"
                            )
                        )
                        raise OrganizationNotFoundError(organization_id=organization_id)

                    span.set_attribute(
                        "current_status",
                        org.status.value
                        if hasattr(org.status, "value")
                        else str(org.status),
                    )

                    # Validate status transition
                    if not org.status.can_be_deactivated():
                        from app.domain.organizations.exceptions import (
                            OrganizationAlreadyInactiveError,
                        )

                        if org.status == org.status.INACTIVE:
                            span.set_status(
                                trace.Status(
                                    trace.StatusCode.ERROR,
                                    "Organization already inactive",
                                )
                            )
                            raise OrganizationAlreadyInactiveError(
                                organization_id=organization_id
                            )
                        else:
                            span.set_status(
                                trace.Status(
                                    trace.StatusCode.ERROR, "Invalid status transition"
                                )
                            )
                            raise ValueError(
                                f"Cannot deactivate organization with status '{org.status.value}'. "
                                f"Must be in ACTIVE status."
                            )

                    # Call domain mutation with reason if provided (returns updated entity and event)
                    deactivated_org, event = org.deactivate(
                        actor_id=actor_id, reason=request.reason
                    )

                    # Persist changes
                    updated_org = await self._repository.update(deactivated_org)

                    # Collect event
                    uow.collect([event])
                    # Commit happens automatically on context exit

                    # Log audit event
                    await self._audit_logger.log_event(
                        event_type="organization_deactivated",
                        user_id=str(actor_id) if actor_id else "system",
                        details={
                            "action": AuditActionEnum.UPDATE,
                            "target_type": AuditTargetTypeEnum.ORGANIZATION,
                            "resource_id": str(updated_org.id),
                            "previous_status": org.status.value
                            if hasattr(org.status, "value")
                            else str(org.status),
                            "new_status": updated_org.status.value
                            if hasattr(updated_org.status, "value")
                            else str(updated_org.status),
                            "reason": request.reason,
                        },
                    )

                    # Commit happens automatically on context exit

                    self._logger.info(
                        "Organization deactivated successfully",
                        extra={
                            "organization_id": updated_org.id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    # Return DTO
                    return OrganizationResponseDTO.model_validate(
                        updated_org, from_attributes=True
                    )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                from app.domain.organizations.exceptions import (
                    OrganizationNotFoundError,
                    OrganizationAlreadyInactiveError,
                )

                if not isinstance(
                    e,
                    (
                        OrganizationNotFoundError,
                        OrganizationAlreadyInactiveError,
                        ValueError,
                    ),
                ):
                    self._logger.error(
                        f"Failed to deactivate organization {organization_id}: {str(e)}"
                    )
                raise
