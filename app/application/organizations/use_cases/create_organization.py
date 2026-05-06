from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.organizations.dto.request.create import CreateOrganizationRequest
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.organizations.entities import Organization
from app.domain.organizations.interfaces import OrganizationRepository
from app.infrastructure.db.unit_of_work import UnitOfWork

tracer = trace.get_tracer(__name__)

from app.domain.organizations.exceptions import (
    OrganizationAlreadyExistsError,
    OrganizationExternalRefExistsError,
)


class CreateOrganizationUseCase:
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
        self, request: CreateOrganizationRequest, actor_id: int | None = None
    ) -> Organization:
        with tracer.start_as_current_span("organizations.create") as span:
            span.set_attribute("organization_name", request.name)
            if actor_id:
                span.set_attribute("actor_id", actor_id)
            if request.external_ref:
                span.set_attribute("external_ref", request.external_ref)

            self._logger.info(
                "Creating organization...",
                extra={
                    "organization_name": request.name,
                    "actor_id": actor_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    # Check if organization already exists by name
                    existing_by_name = await self._repository.exists_by_name(
                        request.name
                    )
                    if existing_by_name:
                        span.set_status(
                            trace.Status(
                                trace.StatusCode.ERROR, "Organization name exists"
                            )
                        )
                        raise OrganizationAlreadyExistsError(name=request.name)

                    # Check if external reference already exists
                    if request.external_ref:
                        existing_by_ref = await self._repository.get_by_external_ref(
                            request.external_ref
                        )
                        if existing_by_ref:
                            span.set_status(
                                trace.Status(
                                    trace.StatusCode.ERROR, "External reference exists"
                                )
                            )
                            raise OrganizationExternalRefExistsError(
                                external_ref=request.external_ref
                            )

                    # Create the entity
                    org, event = Organization.create(
                        name=request.name,
                        external_ref=request.external_ref,
                        created_by=actor_id,
                        actor_id=actor_id,
                    )

                    # Save to database
                    saved_org = await self._repository.create(org)

                    span.set_attribute("organization_id", saved_org.id)

                    # Collect events for publishing
                    uow.collect([event])
                    # Commit happens automatically on context exit

                    await self._audit_logger.log_event(
                        event_type="organization_created",
                        user_id=str(actor_id) if actor_id else "system",
                        details={
                            "action": AuditActionEnum.CREATE,
                            "target_type": AuditTargetTypeEnum.ORGANIZATION,
                            "resource_id": str(saved_org.id),
                            "name": saved_org.name,
                            "external_ref": saved_org.external_ref,
                        },
                    )

                    # Commit happens automatically on context exit

                    self._logger.info(
                        "Organization created successfully",
                        extra={
                            "org_id": saved_org.id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    return saved_org
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                if not isinstance(
                    e,
                    (
                        OrganizationAlreadyExistsError,
                        OrganizationExternalRefExistsError,
                    ),
                ):
                    self._logger.error(f"Failed to create organization: {str(e)}")
                raise
