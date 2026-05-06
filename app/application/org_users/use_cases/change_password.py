from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from app.application.org_users.dto.request.auth import ChangeOrgUserPasswordDTO
from app.application.org_users.dto.response.org_user_response import (
    ChangePasswordResponseDTO,
)
from app.core.middleware.request_context import request_context_var
from app.domain.admin_users.services.email_service import EmailService
from app.domain.org_users.exceptions import (
    OrgUserNotFoundError,
    OrgUserInactiveError,
    InvalidOrgUserCredentialsError,
)
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

if TYPE_CHECKING:
    from app.core.security import Argon2PasswordService

import opentelemetry.trace as trace
from typing import Any
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum

tracer = trace.get_tracer(__name__)


class ChangePasswordUseCase:
    """
    Use case for org users to change their own password.

    This use case handles:
    - Validating the current password
    - Hashing and updating the new password
    - Audit logging for security compliance
    - Proper error handling
    """

    def __init__(
        self,
        repository: OrgUserRepository,
        unit_of_work: UnitOfWork,
        password_service: "Argon2PasswordService",
        email_service: EmailService,
        logger: Any,
        audit_logger: Any,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._password_service = password_service
        self._email_service = email_service
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, user_id: int, password_dto: ChangeOrgUserPasswordDTO
    ) -> ChangePasswordResponseDTO:
        """
        Change the user's password after validating the current password.
        """
        with tracer.start_as_current_span("org_users.change_password") as span:
            span.set_attribute("user_id", user_id)

            request_context = request_context_var.get()
            actor_ip = (
                getattr(request_context, "ip", "unknown")
                if request_context
                else "unknown"
            )
            span.set_attribute("ip_address", actor_ip)

            self._logger.info(
                "Password change attempt initiated",
                extra={
                    "user_id": user_id,
                    "ip_address": actor_ip,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    # 1. Get and validate user
                    user = await self._repository.get_by_id(user_id)
                    if not user:
                        self._logger.warning(
                            "Password change failed - user not found",
                            extra={"user_id": user_id, "ip_address": actor_ip},
                        )
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User not found")
                        )
                        raise OrgUserNotFoundError(user_id=user_id)

                    span.set_attribute("organization_id", user.organization_id)

                    # 2. Check if user is active
                    if not user.is_active:
                        self._logger.warning(
                            "Password change failed - user inactive",
                            extra={"user_id": user_id, "ip_address": actor_ip},
                        )
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User inactive")
                        )
                        raise OrgUserInactiveError(f"User {user_id} is inactive")

                    # 3. Verify current password
                    if not self._password_service.verify(
                        password_dto.current_password, user.password.value
                    ):
                        self._logger.warning(
                            "Password change failed - invalid current password",
                            extra={"user_id": user_id, "ip_address": actor_ip},
                        )

                        # Log failure to audit log
                        await self._audit_logger.log_event(
                            event_type="password_change_failed",
                            user_id=str(user_id),
                            details={
                                "action": AuditActionEnum.PASSWORD_RESET_FAILED,
                                "target_type": AuditTargetTypeEnum.ORG_USER,
                                "reason": "Invalid current password",
                                "ip_address": actor_ip,
                            },
                        )
                        await uow.commit_audit_events()

                        span.set_status(
                            trace.Status(
                                trace.StatusCode.ERROR, "Invalid current password"
                            )
                        )
                        raise InvalidOrgUserCredentialsError(
                            "Current password is incorrect"
                        )

                    # 4. Hash new password
                    hashed_password = self._password_service.hash(
                        password_dto.new_password
                    )

                    # 5. Update password via domain method (generates audit event)
                    updated_user, event = user.change_password(
                        hashed_password, actor_id=user_id
                    )

                    # 6. Update password_changed_at timestamp
                    password_changed_at = datetime.now(timezone.utc)
                    updated_user = updated_user.patch(password_changed_at=password_changed_at)

                    # 7. Persist changes
                    await self._repository.update(updated_user)

                    # 8. Collect audit events
                    uow.collect([event])
                    # Commit happens automatically on context exit

                    # Log success to central audit log
                    await self._audit_logger.log_event(
                        event_type="password_changed",
                        user_id=str(user_id),
                        details={
                            "action": AuditActionEnum.PASSWORD_CHANGE,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(user_id),
                            "organization_id": user.organization_id,
                            "email": user.email.value,
                            "ip_address": actor_ip,
                        },
                    )

                    # 8. Send password change notification email
                    try:
                        user_name = (
                            user.email
                            if hasattr(user.email, "value")
                            else str(user.email)
                        )  # OrgUser only has name field, not first_name/last_name
                        if user.name:
                            user_name = user.name

                        email_response = (
                            await self._email_service.send_password_change_notification(
                                email=str(user.email), user_name=user_name
                            )
                        )

                        if not email_response.success:
                            self._logger.warning(
                                f"Failed to send password change notification to {user.email}: {email_response.error_message}"
                            )
                        else:
                            self._logger.info(
                                f"Password change notification sent to {user.email}, message ID: {email_response.message_id}"
                            )
                    except Exception as e:
                        self._logger.error(
                            f"Error sending password change notification: {e}"
                        )
                        # Continue with success response as email is non-critical

                    await uow.commit()

                    self._logger.info(
                        "Password changed successfully",
                        extra={
                            "user_id": user_id,
                            "ip_address": actor_ip,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    span.set_status(trace.Status(trace.StatusCode.OK))

                    return ChangePasswordResponseDTO(
                        success=True,
                        message="Password changed successfully",
                        user_id=user_id,
                        timestamp=event.occurred_at
                        if event.occurred_at
                        else datetime.now(timezone.utc),
                    )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                if not isinstance(
                    e,
                    (
                        OrgUserNotFoundError,
                        OrgUserInactiveError,
                        InvalidOrgUserCredentialsError,
                    ),
                ):
                    self._logger.error(
                        f"Failed to change password for {user_id}: {str(e)}"
                    )
                raise
