from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.entities import OrgUser
from app.domain.org_users.exceptions import OrgUserNotFoundError
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class DeleteOrgUserUseCase:
    """
    Elite Soft-Delete Organization User Use Case – 2025 Gold Standard

    - Never hard-deletes
    - Uses domain method `soft_delete()` → immutable, pure
    - Records who deleted (audit trail)
    - Prevents self-deletion
    - Returns success status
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
        self, user_id: int, actor_id: int | None = None, actor_is_admin: bool = False
    ) -> bool:
        """
        Soft-deletes an organization user.
        Cannot delete self.
        """
        with tracer.start_as_current_span("org_users.delete") as span:
            span.set_attribute("user_id", user_id)
            if actor_id:
                span.set_attribute("actor_id", actor_id)

            self._logger.info(
                "Deleting org user...",
                extra={
                    "user_id": user_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            # Prevent self-deletion
            if actor_id and user_id == actor_id:
                span.set_status(
                    trace.Status(trace.StatusCode.ERROR, "Self-deletion detected")
                )
                raise ValueError("You cannot delete your own account")

            try:
                async with self._unit_of_work as uow:
                    session = uow.session

                    # 1. Fetch target user (must exist and not already deleted)
                    target_user = await self._get_user(user_id, session)
                    span.set_attribute("organization_id", target_user.organization_id)

                    # 2. Validate user can be deleted
                    self._validate_user_for_deletion(target_user)

                    # 3. Apply soft-delete via pure domain method
                    deleted_user, event = target_user.soft_delete(
                        actor_id=actor_id, actor_is_admin=actor_is_admin
                    )

                    # 4. Persist via repository
                    await self._repository.update(deleted_user)

                    # 5. Collect events for publishing
                    uow.collect([event])
                    # Commit happens automatically on context exit
                    await self._audit_logger.log_event(
                        event_type="org_user_deleted",
                        user_id=str(actor_id) if actor_id else "system",
                        details={
                            "action": AuditActionEnum.DELETE,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(user_id),
                            "organization_id": target_user.organization_id,
                            "email": target_user.email.value,
                        },
                    )

                    await uow.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        "Org user deleted successfully",
                        extra={
                            "user_id": user_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    return True
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                if not isinstance(
                    e, OrgUserNotFoundError
                ) and "already deleted" not in str(e):
                    self._logger.error(f"Failed to delete org user {user_id}: {str(e)}")
                raise

    async def _get_user(self, user_id: int, session) -> OrgUser:
        """Retrieve and validate existing user."""
        user = await self._repository.get_by_id(user_id)
        if not user:
            self._logger.warning("User not found for deletion", user_id=user_id)
            raise OrgUserNotFoundError(user_id=user_id)
        return user

    @staticmethod
    def _validate_user_for_deletion(user: OrgUser) -> None:
        """Validate that the user can be deleted."""
        if user.is_deleted:
            raise ValueError("User already deleted")
