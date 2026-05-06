from __future__ import annotations

from typing import Any
from typing import Optional

import opentelemetry.trace as trace

from app.application.org_users.dto.request.role_management import (
    UserRoleResponseDTO,
    UserRoleUpdateDTO,
)
from app.domain.enums import OrgUserRoleEnum
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.exceptions import OrgUserNotFoundError
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class SetUserRoleUseCase:
    def __init__(
        self,
        repository: OrgUserRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
        audit_logger: Any,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self,
        user_id: int,
        role_update: UserRoleUpdateDTO,
        actor_id: Optional[int] = None,
    ) -> UserRoleResponseDTO:
        with tracer.start_as_current_span("org_users.set_role") as span:
            span.set_attribute("user_id", user_id)
            span.set_attribute(
                "new_role",
                role_update.role.value
                if hasattr(role_update.role, "value")
                else str(role_update.role),
            )
            if actor_id:
                span.set_attribute("actor_id", actor_id)

            self._logger.info(
                "Setting user role...",
                extra={
                    "user_id": user_id,
                    "new_role": str(role_update.role),
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            # Prevent self-role modification
            if actor_id == user_id:
                span.set_status(
                    trace.Status(trace.StatusCode.ERROR, "Self-modification denied")
                )
                raise ValueError("Users cannot modify their own role")

            try:
                async with self._unit_of_work as uow:
                    session = uow.session

                    if session is None:
                        raise RuntimeError("Unit of work session is None")
                    user = await self._repository.get_by_id(user_id)
                    if not user:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User not found")
                        )
                        raise OrgUserNotFoundError(user_id=user_id)

                    span.set_attribute("organization_id", user.organization_id)

                    previous_role = user.role if user.role else OrgUserRoleEnum.USER
                    span.set_attribute(
                        "previous_role",
                        previous_role.value
                        if hasattr(previous_role, "value")
                        else str(previous_role),
                    )

                    changed_user, event = user.change_role(role_update.role, actor_id)

                    updated_user = await self._repository.save(changed_user)

                    uow.collect([event])
                    # Commit happens automatically on context exit
                    # Log audit event
                    await self._audit_logger.log_event(
                        event_type="org_user_role_updated",
                        user_id=str(actor_id) if actor_id else "system",
                        details={
                            "action": AuditActionEnum.UPDATE,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(user.id),
                            "organization_id": user.organization_id,
                            "email": user.email.value,
                            "previous_role": previous_role.value
                            if hasattr(previous_role, "value")
                            else str(previous_role),
                            "new_role": role_update.role.value
                            if hasattr(role_update.role, "value")
                            else str(role_update.role),
                            "reason": role_update.reason,
                        },
                    )

                    await uow.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        "User role updated successfully",
                        extra={
                            "user_id": user_id,
                            "new_role": str(role_update.role),
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return UserRoleResponseDTO(
                        user_id=updated_user.id,
                        user_name=updated_user.name,
                        user_email=updated_user.email.value,
                        current_role=role_update.role,
                        previous_role=previous_role,
                        changed_by=(str(actor_id) if actor_id else None),
                        changed_at=updated_user.updated_at.isoformat(),  # Use the actual update time from the user entity
                        reason=role_update.reason,
                    )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                if not isinstance(e, (OrgUserNotFoundError, ValueError)):
                    self._logger.error(
                        f"Failed to set user role for {user_id}: {str(e)}"
                    )
                raise
