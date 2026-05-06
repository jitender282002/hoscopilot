from __future__ import annotations

from typing import Dict, Any
from typing import TYPE_CHECKING

from app.application.org_users.dto.request.update import UpdateOrgUserRequest
from app.domain.org_users.entities import OrgUser
from app.domain.org_users.exceptions import (
    OrgUserNotFoundError,
    OrgUserAlreadyExistsError,
)
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.username import Username

if TYPE_CHECKING:
    from app.core.security import Argon2PasswordService

import opentelemetry.trace as trace
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum

tracer = trace.get_tracer(__name__)


class UpdateOrgUserUseCase:
    """
    Use case for updating an organization user with proper validation and business logic.

    Handles:
    - Permission checks
    - Field validation
    - Conflict detection
    - Domain events
    - Audit trail
    """

    def __init__(
        self,
        repository: OrgUserRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
        password_service: "Argon2PasswordService",
        audit_logger: Any,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._password_service = password_service
        self._audit_logger = audit_logger

    async def execute(
        self, user_id: int, request: UpdateOrgUserRequest, actor_id: int | None = None
    ) -> OrgUser:
        """Update organization user with comprehensive validation."""
        with tracer.start_as_current_span("org_users.update") as span:
            span.set_attribute("user_id", user_id)
            if actor_id:
                span.set_attribute("actor_id", actor_id)

            self._logger.info(
                "Updating org user...",
                extra={
                    "user_id": user_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            async with self._unit_of_work as uow:
                try:
                    # 1. Get and validate existing user
                    user = await self._get_user(user_id, uow.session)
                    span.set_attribute("organization_id", user.organization_id)

                    # 2. Detect self-update and apply restrictions
                    is_self_update = actor_id is not None and user_id == actor_id

                    # 3. Prepare update data with self-update restrictions
                    update_data = self._prepare_update_data(request, is_self_update)

                    if not update_data:
                        self._logger.info(
                            "No updates to apply", extra={"user_id": user_id}
                        )
                        return user

                    # 4. Check for self-role change attempts and throw error

                    # 4. Check for conflicts
                    await self._check_for_conflicts(user, update_data)

                    # 5. Apply updates via domain methods
                    events: list = []
                    updated_user = self._apply_updates(
                        user, update_data, actor_id, events
                    )

                    # 6. Persist changes
                    saved_user = await self._repository.update(updated_user)

                    # 7. Collect events for publishing
                    uow.collect(events)
                    # Commit happens automatically on context exit

                    # Log audit event
                    await self._audit_logger.log_event(
                        event_type="org_user_updated",
                        user_id=str(actor_id) if actor_id else "system",
                        details={
                            "action": AuditActionEnum.UPDATE,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(saved_user.id),
                            "organization_id": saved_user.organization_id,
                            "updated_fields": list(update_data.keys()),
                        },
                    )

                    await uow.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        "Org user updated successfully",
                        extra={
                            "user_id": saved_user.id,
                            "updated_fields": list(update_data.keys()),
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    return saved_user

                except Exception as e:
                    span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                    if not isinstance(e, OrgUserNotFoundError):
                        self._logger.error(
                            f"Failed to update org user {user_id}: {str(e)}"
                        )
                    raise

    async def _get_user(self, user_id: int, session) -> OrgUser:
        """Retrieve and validate existing user."""
        user = await self._repository.get_by_id(user_id)
        if not user:
            self._logger.warning("User not found", user_id=user_id)
            raise OrgUserNotFoundError(user_id=user_id)
        return user

    @staticmethod
    def _prepare_update_data(
        request: UpdateOrgUserRequest, is_self_update: bool = False
    ) -> Dict[str, Any]:
        """Prepare update data from DTO, excluding unset values."""
        update_data = request.model_dump(exclude_unset=True)

        # For self-updates, restrict sensitive fields (as backup)
        if is_self_update:
            # Remove fields that shouldn't be changed in self-updates
            update_data.pop("role", None)
            update_data.pop("permissions", None)
            update_data.pop("status", None)
            update_data.pop("is_active", None)

        # Remove None values to avoid unnecessary updates
        return {k: v for k, v in update_data.items() if v is not None}

    async def _check_for_conflicts(
        self, user: OrgUser, update_data: Dict[str, Any]
    ) -> None:
        """Check for email/username conflicts excluding current user."""
        # Email conflict check
        if "email" in update_data and update_data["email"] != user.email.value:
            if await self._repository.exists_by_email(
                update_data["email"],
                user.organization_id,
                exclude_user_id=user.id,
            ):
                raise OrgUserAlreadyExistsError(
                    email=update_data["email"], organization_id=user.organization_id
                )

        # Username conflict check
        if "username" in update_data and update_data["username"] != user.username.value:
            if await self._repository.exists_by_username(
                update_data["username"],
                user.organization_id,
                exclude_user_id=user.id,
            ):
                raise OrgUserAlreadyExistsError(
                    username=update_data["username"],
                    organization_id=user.organization_id,
                )

    def _apply_updates(
        self,
        user: OrgUser,
        update_data: Dict[str, Any],
        actor_id: int | None,
        events: list,
    ) -> OrgUser:
        """Apply updates to user entity via domain methods."""
        # Update email (no specific domain method, use patch)
        if "email" in update_data:
            email_vo = Email(update_data["email"])
            user = user.patch(email=email_vo)

        # Update username (no specific domain method, use patch)
        if "username" in update_data:
            username_vo = Username(update_data["username"])
            user = user.patch(username=username_vo)

        # Update simple fields directly (no events needed)
        if "name" in update_data:
            user = user.patch(name=update_data["name"])

        # Update profile photo URL
        if "profile_photo_url" in update_data:
            user = user.patch(profile_photo_url=update_data["profile_photo_url"])

        return user
