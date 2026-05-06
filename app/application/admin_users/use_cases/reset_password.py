from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.admin_users.dto.request.auth import ResetPasswordDTO
from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.core.config import Settings
from app.domain.admin_users.events import (
    event_password_reset_completed,
)
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.auth.services.password_service import PasswordService
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class ResetPasswordUseCase:
    """
    Use case for resetting password with a token.

    Handles:
    - Token validation
    - Password validation
    - Password hashing
    - Token invalidation
    - Audit logging
    """

    def __init__(
        self,
        repository: AdminUserRepository,
        password_service: PasswordService,
        unit_of_work: UnitOfWork,
        settings: Settings,
        logger: Any,
        audit_logger: Any,
    ) -> None:
        self._repository = repository
        self._password_service = password_service
        self._unit_of_work = unit_of_work
        self._settings = settings
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(self, payload: ResetPasswordDTO) -> AdminResponseDTO:
        """
        Reset password using a valid token.

        Args:
            payload: ResetPasswordDTO containing token and new password

        Returns:
            AdminResponseDTO: Updated admin user data

        Raises:
            ValueError: If token is invalid, expired, or validation fails
        """
        with tracer.start_as_current_span("admin_users.reset_password") as span:
            span.set_attribute("ip_address", payload.ip_address or "unknown")

            self._logger.info(
                "Password reset requested",
                extra={
                    "ip_address": payload.ip_address,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    # First validate the token to get user data
                    token_data = await self._password_service.validate_reset_token(
                        payload.token
                    )
                    span.set_attribute("user_id", token_data.user_id)

                    # Use unified password service to reset password
                    await self._password_service.reset_password(
                        token=payload.token,
                        new_password=payload.new_password,
                        user_repository=self._repository,
                    )

                    # Get the updated admin user
                    admin_user = await self._repository.get_by_id(token_data.user_id)
                    if not admin_user:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User not found")
                        )
                        raise ValueError("User not found")

                    # Create audit event for successful password reset
                    reset_event = event_password_reset_completed(
                        user=admin_user,
                        actor_id=None,  # Self-initiated password reset
                        ip_address=payload.ip_address,
                        user_agent=payload.user_agent,
                    )
                    uow.collect([reset_event])

                    # Log audit event
                    await self._audit_logger.log_event(
                        event_type="admin_password_reset",
                        user_id=str(admin_user.id),
                        details={
                            "action": AuditActionEnum.PASSWORD_RESET_COMPLETED,
                            "target_type": AuditTargetTypeEnum.ADMIN_USER,
                            "resource_id": str(admin_user.id),
                            "ip_address": payload.ip_address,
                            "user_agent": payload.user_agent,
                        },
                    )

                    # Commit the transaction
                    # The commit happens automatically on context exit for UnitOfWork

                    self._logger.info(
                        "Password reset successful",
                        extra={
                            "user_id": admin_user.id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    # Return the updated admin user
                    return AdminResponseDTO(
                        id=admin_user.id,
                        name=admin_user.name,
                        email=str(admin_user.email),
                        username=str(admin_user.username),
                        role=admin_user.role,
                        is_active=admin_user.is_active,
                        created_at=admin_user.created_at,
                        updated_at=admin_user.updated_at,
                        last_login_at=admin_user.last_login_at,
                    )

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(
                    f"Password reset failed: {str(e)}",
                    extra={"trace_id": span.get_span_context().trace_id},
                )

                # Create audit event for failed password reset only if we have user info
                # (event function requires user object to access user.id)
                # For invalid tokens, we don't have a user, so we skip the event
                # The error will still be logged above
                raise
