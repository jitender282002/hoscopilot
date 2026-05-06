from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.org_users.dto.response.org_user_response import OrgUserResponseDTO
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.exceptions import OrgUserNotFoundError
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class RestoreOrgUserUseCase:
    """
    Use case to restore a soft-deleted organization user.
    """

    def __init__(
        self,
        repository: OrgUserRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
        audit_logger: Any,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, user_id: int, actor_id: int | None = None
    ) -> OrgUserResponseDTO:
        """
        Restore a soft-deleted organization user.
        """

    async def execute(
        self,
        user_id: int,
        actor_id: int | None = None,
        actor_role: str | None = None,
        actor_is_admin: bool = False,
    ) -> OrgUserResponseDTO:
        """
        Restore a soft-deleted organization user.
        """
        with tracer.start_as_current_span("org_users.restore") as span:
            span.set_attribute("user_id", user_id)
            if actor_id:
                span.set_attribute("actor_id", actor_id)

            self._logger.info(
                "Restoring org user...",
                extra={
                    "user_id": user_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    # 1. Fetch target user (must exist, even if deleted)
                    user = await self._repository.get_by_id(
                        user_id, include_deleted=True
                    )
                    if not user:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User not found")
                        )
                        raise OrgUserNotFoundError(user_id=user_id)

                    span.set_attribute("organization_id", user.organization_id)

                    # 2. Check permissions
                    # Regular org users cannot restore org user admins
                    # We check if target is admin, and if actor is NOT admin (system or org admin)
                    if user.role == "admin" and not actor_is_admin:
                        if actor_role != "admin":
                            raise ValueError(
                                "Regular org users cannot restore org admin accounts"
                            )

                    # 3. Check if already active (not deleted)
                    if not user.is_deleted:
                        raise ValueError("User is not deleted")

                    # 3. Apply restore via pure domain method
                    restored_user, event = user.restore(actor_id=actor_id)

                    # 4. Persist via repository
                    await self._repository.update(restored_user)

                    # 5. Collect event
                    uow.collect([event])
                    # Commit happens automatically on context exit
                    await self._audit_logger.log_event(
                        event_type="org_user_restored",
                        user_id=str(actor_id) if actor_id else "system",
                        details={
                            "action": AuditActionEnum.RESTORE,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(user.id),
                            "organization_id": user.organization_id,
                            "email": user.email.value,
                        },
                    )

                    await uow.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        "Org user restored successfully",
                        extra={
                            "user_id": user_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    return OrgUserResponseDTO.model_validate(
                        restored_user, from_attributes=True
                    )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(f"Failed to restore org user {user_id}: {str(e)}")
                raise
