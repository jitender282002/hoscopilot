from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.org_users.dto.request.create import CreateOrgUserRequest
from app.core.security import Argon2PasswordService
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.entities import OrgUser
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.organizations.interfaces import OrganizationRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.username import Username

tracer = trace.get_tracer(__name__)


class CreateOrgUser:
    def __init__(
        self,
        repository: OrgUserRepository,
        organization_repository: OrganizationRepository,
        unit_of_work: UnitOfWork,
        password_service: Argon2PasswordService,
        logger: Any,
        audit_logger: Any,
    ):
        self._repository = repository
        self._organization_repository = organization_repository
        self._unit_of_work = unit_of_work
        self._password_service = password_service
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, request: CreateOrgUserRequest, actor_id: int | None = None
    ) -> OrgUser:
        with tracer.start_as_current_span("org_users.create") as span:
            span.set_attribute("email", request.email)
            span.set_attribute("organization_id", request.organization_id)
            span.set_attribute("username", request.username)
            if actor_id:
                span.set_attribute("actor_id", actor_id)

            self._logger.info(
                f"Creating org user: {request.email}",
                extra={
                    "email": request.email,
                    "organization_id": request.organization_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                # Validate organization exists
                organization_exists = await self._organization_repository.exists(
                    request.organization_id
                )
                if not organization_exists:
                    from app.domain.organizations.exceptions import (
                        OrganizationNotFoundError,
                    )

                    raise OrganizationNotFoundError(
                        organization_id=request.organization_id
                    )

                async with self._unit_of_work as uow:
                    # Check if user already exists in the organization
                    existing_email = await self._repository.exists_by_email(
                        request.email, request.organization_id
                    )
                    if existing_email:
                        from app.domain.org_users.exceptions import (
                            OrgUserAlreadyExistsError,
                        )

                        raise OrgUserAlreadyExistsError(
                            email=request.email, organization_id=request.organization_id
                        )

                    existing_username = await self._repository.exists_by_username(
                        request.username, request.organization_id
                    )
                    if existing_username:
                        from app.domain.org_users.exceptions import (
                            OrgUserAlreadyExistsError,
                        )

                        raise OrgUserAlreadyExistsError(
                            username=request.username,
                            organization_id=request.organization_id,
                        )

                    # Create the entity
                    hashed_password = self._password_service.hash(request.password)
                    email_vo = Email(request.email)
                    username_vo = Username(request.username)

                    user, event = OrgUser.create(
                        username=username_vo,
                        email=email_vo,
                        password=hashed_password,
                        role=request.role,
                        organization_id=request.organization_id,
                        name=request.name,
                        permissions=request.permissions or [],
                        actor_id=actor_id,
                    )

                    # Save to database
                    saved_user = await self._repository.create(user)

                    # Collect events for publishing
                    uow.collect([event])
                    # Commit happens automatically on context exit
                    await self._audit_logger.log_event(
                        event_type="org_user_created",
                        user_id=str(actor_id) if actor_id else "system",
                        details={
                            "action": AuditActionEnum.CREATE,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(saved_user.id)
                            if hasattr(saved_user, "id")
                            else None,
                            "organization_id": request.organization_id,
                            "email": request.email,
                            "role": request.role.value
                            if hasattr(request.role, "value")
                            else str(request.role),
                        },
                    )

                    await uow.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        f"Org user created successfully: {saved_user.id}",
                        extra={
                            "user_id": saved_user.id,
                            "organization_id": request.organization_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    return saved_user

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(f"Failed to create org user: {str(e)}")
                raise
