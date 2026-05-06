from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.organizations.dto.request.update import UpdateOrganizationRequest
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.organizations.entities import Organization
from app.domain.organizations.interfaces import OrganizationRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class UpdateOrganization:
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
        request: UpdateOrganizationRequest,
        actor_id: int | None = None,
    ) -> Organization:
        with tracer.start_as_current_span("organizations.update") as span:
            span.set_attribute("organization_id", organization_id)
            if actor_id:
                span.set_attribute("actor_id", actor_id)

            self._logger.info(
                "Updating organization...",
                extra={
                    "organization_id": organization_id,
                    "actor_id": actor_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    # Get existing organization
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

                    events = []

                    # Update name if provided
                    if request.name:
                        # Check if name already exists (but not the same org)
                        existing_by_name = await self._repository.get_by_name(
                            request.name
                        )
                        if existing_by_name and existing_by_name.id != organization_id:
                            from app.domain.organizations.exceptions import (
                                OrganizationAlreadyExistsError,
                            )

                            span.set_status(
                                trace.Status(
                                    trace.StatusCode.ERROR, "Name already exists"
                                )
                            )
                            raise OrganizationAlreadyExistsError(name=request.name)

                        org, event = org.update_name(request.name, actor_id)
                        events.append(event)

                        # Log audit event for name change
                        await self._audit_logger.log_event(
                            event_type="organization_updated_name",
                            user_id=str(actor_id) if actor_id else "system",
                            details={
                                "action": AuditActionEnum.UPDATE,
                                "target_type": AuditTargetTypeEnum.ORGANIZATION,
                                "resource_id": str(org.id),
                                "field": "name",
                                "value": request.name,
                            },
                        )

                    # Update external reference if provided
                    if request.external_ref is not None:
                        # Check if external ref already exists (but not the same org)
                        if request.external_ref:
                            existing_by_ref = (
                                await self._repository.get_by_external_ref(
                                    request.external_ref
                                )
                            )
                            if (
                                existing_by_ref
                                and existing_by_ref.id != organization_id
                            ):
                                from app.domain.organizations.exceptions import (
                                    OrganizationExternalRefExistsError,
                                )

                                span.set_status(
                                    trace.Status(
                                        trace.StatusCode.ERROR,
                                        "External reference exists",
                                    )
                                )
                                raise OrganizationExternalRefExistsError(
                                    external_ref=request.external_ref
                                )

                        org, event = org.update_external_ref(
                            request.external_ref, actor_id
                        )
                        events.append(event)

                        # Log audit event for external_ref change
                        await self._audit_logger.log_event(
                            event_type="organization_updated_external_ref",
                            user_id=str(actor_id) if actor_id else "system",
                            details={
                                "action": AuditActionEnum.UPDATE,
                                "target_type": AuditTargetTypeEnum.ORGANIZATION,
                                "resource_id": str(org.id),
                                "field": "external_ref",
                                "value": request.external_ref,
                            },
                        )

                    # Status changes are not allowed via generic update use case

                    # Collect all events
                    if events:
                        uow.collect(events)
                    # Commit happens automatically on context exit
                    updated_org = await self._repository.update(org)

                    self._logger.info(
                        "Organization updated successfully",
                        extra={
                            "organization_id": updated_org.id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    return updated_org
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                from app.domain.organizations.exceptions import (
                    OrganizationNotFoundError,
                )

                if not isinstance(e, (OrganizationNotFoundError, ValueError)):
                    self._logger.error(
                        f"Failed to update organization {organization_id}: {str(e)}"
                    )
                raise
