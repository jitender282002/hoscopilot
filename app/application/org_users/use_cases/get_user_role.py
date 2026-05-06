from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.org_users.dto.request.role_management import UserRoleResponseDTO
from app.domain.enums import OrgUserRoleEnum
from app.domain.org_users.exceptions import OrgUserNotFoundError
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class GetUserRoleUseCase:
    def __init__(
        self, repository: OrgUserRepository, unit_of_work: UnitOfWork, logger: Any
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, user_id: int) -> UserRoleResponseDTO:
        with tracer.start_as_current_span("org_users.get_role") as span:
            span.set_attribute("user_id", user_id)

            try:
                async with self._unit_of_work as uow:
                    user = await self._repository.get_by_id(user_id)
                    if not user:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User not found")
                        )
                        raise OrgUserNotFoundError(user_id=user_id)

                    span.set_attribute("organization_id", user.organization_id)
                    current_role = user.role if user.role else OrgUserRoleEnum.USER
                    span.set_attribute(
                        "current_role",
                        current_role.value
                        if hasattr(current_role, "value")
                        else str(current_role),
                    )

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        f"Retrieved user role for {user.id}",
                        extra={
                            "user_id": user.id,
                            "role": current_role.value
                            if hasattr(current_role, "value")
                            else str(current_role),
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return UserRoleResponseDTO(
                        user_id=user.id,
                        user_name=user.name,
                        user_email=user.email.value,
                        current_role=current_role,
                        previous_role=None,
                        changed_by=None,
                        changed_at=None,
                        reason=None,
                    )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                if not isinstance(e, OrgUserNotFoundError):
                    self._logger.error(
                        f"Failed to get user role for {user_id}: {str(e)}"
                    )
                raise
