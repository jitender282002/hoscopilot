from __future__ import annotations

from typing import Any
from typing import Optional

import opentelemetry.trace as trace

from app.application.admin_users.dto.request.auth import ChangePasswordDTO
from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.core.exceptions import BadRequestException
from app.core.security import Argon2PasswordService
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums import AdminRoleEnum
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class ChangePasswordUseCase:
    """
    Use case for changing an admin user's password.

    Handles:
    - Password hashing
    - Password validation
    - Password history (if implemented)
    - Audit logging
    """

    def __init__(
        self,
        repository: AdminUserRepository,
        unit_of_work: UnitOfWork,
        password_service: Argon2PasswordService,
        logger: Any,
        audit_logger: Any,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._password_service = password_service
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self,
        admin_id: int,
        payload: ChangePasswordDTO,
        *,
        current_admin: Optional[AdminUser] = None,
    ) -> "AdminResponseDTO":
        """
        Change an admin user's password.

        Args:
            admin_id: ID of the admin whose password to change
            payload: ChangePasswordDTO containing current and new passwords
            current_admin: Admin making the change (optional, defaults to self-change)

        Returns:
            AdminResponseDTO: Updated admin user data

        Raises:
            ValueError: If validation fails
            PermissionError: If current admin is not authorized
        """
        with tracer.start_as_current_span("admin_users.change_password") as span:
            span.set_attribute("admin_id", admin_id)
            if current_admin:
                span.set_attribute("actor_id", current_admin.id)

            self._logger.info(
                "Password change requested",
                extra={
                    "admin_id": admin_id,
                    "actor_id": current_admin.id if current_admin else admin_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                # 1. Verify current admin has permission (if current_admin is provided)
                if (
                    current_admin
                    and current_admin.role != AdminRoleEnum.SUPERADMIN
                    and current_admin.id != admin_id
                ):
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Permission denied")
                    )
                    raise PermissionError("You can only change your own password")

                async with self._unit_of_work as uow:
                    # 2. Get the target admin
                    target_admin = await self._repository.get_by_id(admin_id)
                    if not target_admin:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "Admin not found")
                        )
                        raise ValueError("Admin not found")

                    # 3. Verify current password if not a superadmin changing another admin's password
                    if (
                        not current_admin
                        or current_admin.role != AdminRoleEnum.SUPERADMIN
                        or current_admin.id == admin_id
                    ):
                        if not self._password_service.verify(
                            payload.current_password, target_admin.password.value
                        ):
                            span.set_status(
                                trace.Status(
                                    trace.StatusCode.ERROR, "Incorrect password"
                                )
                            )
                            raise BadRequestException(
                                detail="Current password is incorrect",
                                code="INCORRECT_CURRENT_PASSWORD",
                            )

                    # 4. Validate new password
                    if len(payload.new_password) < 8:
                        raise BadRequestException(
                            detail="Password must be at least 8 characters long",
                            code="PASSWORD_TOO_SHORT",
                        )

                    # 5. Check if new password is same as old password
                    if self._password_service.verify(
                        payload.new_password, target_admin.password.value
                    ):
                        raise BadRequestException(
                            detail="New password must be different from current password",
                            code="SAME_AS_CURRENT_PASSWORD",
                        )

                    # 6. Hash the new password
                    hashed_password = self._password_service.hash(payload.new_password)

                    # 7. Determine actor_id
                    actor_id = current_admin.id if current_admin else admin_id

                    # 8. Update password through domain method (generates audit event)
                    updated_admin, event = target_admin.change_password(
                        hashed_password, actor_id=actor_id
                    )

                    # 9. Persist changes
                    await self._repository.update(updated_admin)

                    # 10. Collect events (commit happens automatically on context exit)
                    uow.collect([event])
                    span.set_attribute("admin.events_collected", True)

                    # 11. Log audit event
                    await self._audit_logger.log_event(
                        event_type="admin_password_changed",
                        user_id=str(actor_id),
                        details={
                            "action": AuditActionEnum.PASSWORD_CHANGE,
                            "target_type": AuditTargetTypeEnum.ADMIN_USER,
                            "resource_id": str(admin_id),
                            "self_change": actor_id == admin_id,
                        },
                    )

                    # Commit happens automatically on context exit

                    self._logger.info(
                        "Password changed successfully",
                        extra={
                            "admin_id": admin_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    # 13. Return the updated admin user
                    return AdminResponseDTO.model_validate(
                        updated_admin, from_attributes=True
                    )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                if not isinstance(
                    e, (ValueError, PermissionError, BadRequestException)
                ):
                    self._logger.error(f"Password change failed: {str(e)}")
                raise
