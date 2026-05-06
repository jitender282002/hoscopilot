from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.organizations.dto.response import OrganizationResponseDTO
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.organizations.exceptions import OrganizationNotFoundError
from app.domain.organizations.interfaces import OrganizationRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class RestoreOrganization:
    """
    Use case to restore a soft-deleted organization.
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
        self,
        organization_id: int,
        actor_id: int | None = None,
    ) -> OrganizationResponseDTO:
        """
        Restore a soft-deleted organization.
        """
        with tracer.start_as_current_span("organizations.restore") as span:
            span.set_attribute("organization_id", organization_id)
            if actor_id:
                span.set_attribute("actor_id", actor_id)

            self._logger.info(
                "Restoring organization...",
                extra={
                    "organization_id": organization_id,
                    "actor_id": actor_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    # 1. Fetch target organization including deleted ones (for restore operation)
                    org = await self._repository.get_by_id_including_deleted(
                        organization_id
                    )

                    if not org:
                        span.set_status(
                            trace.Status(
                                trace.StatusCode.ERROR, "Organization not found"
                            )
                        )
                        raise OrganizationNotFoundError(organization_id=organization_id)

                    # 2. Check if already active (not deleted)
                    if not org.is_deleted:
                        span.set_status(
                            trace.Status(
                                trace.StatusCode.ERROR, "Organization not deleted"
                            )
                        )
                        raise ValueError("Organization is not deleted")

                    # 3. Apply restore via pure domain method
                    restored_org, event = org.restore(actor_id)

                    # 4. Update the organization in the repository
                    await self._repository.update(restored_org)

                    # 5. Collect restore event
                    uow.collect([event])
                    # Commit happens automatically on context exit
                    await self._audit_logger.log_event(
                        event_type="organization_restored",
                        user_id=str(actor_id) if actor_id else "system",
                        details={
                            "action": AuditActionEnum.RESTORE,
                            "target_type": AuditTargetTypeEnum.ORGANIZATION,
                            "resource_id": str(organization_id),
                            "name": restored_org.name,
                        },
                    )

                    await uow.commit()

                    self._logger.info(
                        "Organization restored successfully",
                        extra={
                            "organization_id": organization_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    return OrganizationResponseDTO.model_validate(
                        restored_org, from_attributes=True
                    )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))

                if not isinstance(e, (OrganizationNotFoundError, ValueError)):
                    self._logger.error(
                        f"Failed to restore organization {organization_id}: {str(e)}"
                    )
                raise
