from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.organizations.dto.request import DeleteOrganizationDTO
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.organizations.interfaces import OrganizationRepository
from app.infrastructure.db.unit_of_work import UnitOfWork

tracer = trace.get_tracer(__name__)


class DeleteOrganization:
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
        request: DeleteOrganizationDTO,
        organization_id: int,
        actor_id: int | None = None,
    ) -> bool:
        with tracer.start_as_current_span("organizations.delete") as span:
            span.set_attribute("organization_id", organization_id)
            if actor_id:
                span.set_attribute("actor_id", actor_id)

            self._logger.info(
                "Deleting organization...",
                extra={
                    "organization_id": organization_id,
                    "actor_id": actor_id,
                    "reason": request.reason,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    org = await self._repository.get_by_id(organization_id)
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

                    # Soft delete using domain method
                    deleted_org, event = org.soft_delete(actor_id)

                    # Update the organization in the repository
                    await self._repository.update(deleted_org)

                    # Collect delete event
                    uow.collect([event])
                    # Commit happens automatically on context exit
                    # Log audit event
                    await self._audit_logger.log_event(
                        event_type="organization_deleted",
                        user_id=str(actor_id) if actor_id else "system",
                        details={
                            "action": AuditActionEnum.DELETE,
                            "target_type": AuditTargetTypeEnum.ORGANIZATION,
                            "resource_id": str(organization_id),
                            "name": org.name,
                            "reason": request.reason,
                        },
                    )

                    # Commit happens automatically on context exit

                    self._logger.info(
                        "Organization deleted successfully",
                        extra={
                            "organization_id": organization_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    return True
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                from app.domain.organizations.exceptions import (
                    OrganizationNotFoundError,
                )

                if not isinstance(e, OrganizationNotFoundError):
                    self._logger.error(
                        f"Failed to delete organization {organization_id}: {str(e)}"
                    )
                raise
