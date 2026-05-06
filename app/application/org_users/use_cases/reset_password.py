from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.org_users.dto.request.password_reset import ResetPasswordDTO
from app.application.org_users.dto.response.org_user_response import OrgUserResponseDTO
from app.domain.auth.services.password_service import PasswordService
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.events import (
    event_password_reset_completed,
    event_password_reset_failed,
)
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.org_users.repository_impl import OrgUserRepositoryImpl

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
        repository: OrgUserRepositoryImpl,
        password_service: PasswordService,
        unit_of_work: UnitOfWork,
        logger: Any,
        audit_logger: Any,
    ) -> None:
        self._repository = repository
        self._password_service = password_service
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(self, payload: ResetPasswordDTO) -> OrgUserResponseDTO:
        """
        Reset password using a valid token.
        """
        with tracer.start_as_current_span("org_users.reset_password") as span:
            if payload.ip_address:
                span.set_attribute("ip_address", payload.ip_address)

            async with self._unit_of_work:
                try:
                    # First validate the token to get user data
                    token_data = await self._password_service.validate_reset_token(
                        payload.token
                    )
                    email = token_data.email
                    span.set_attribute("email", email)

                    self._logger.info(
                        "Password reset attempt",
                        extra={
                            "email": email,
                            "ip_address": payload.ip_address,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    # Use unified password service to reset password
                    await self._password_service.reset_password(
                        token=payload.token,
                        new_password=payload.new_password,
                        user_repository=self._repository,
                    )

                    # Get the updated org user
                    org_user = await self._repository.get_by_email(email)
                    if not org_user:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User not found")
                        )
                        raise ValueError("User not found")

                    # Update password_changed_at timestamp
                    from datetime import datetime, timezone
                    password_changed_at = datetime.now(timezone.utc)
                    org_user = org_user.patch(password_changed_at=password_changed_at)
                    await self._repository.update(org_user)

                    span.set_attribute("user_id", org_user.id)
                    span.set_attribute("organization_id", org_user.organization_id)

                    # Create audit event for successful password reset
                    reset_event = event_password_reset_completed(
                        user=org_user,
                        actor_id=None,  # Self-initiated password reset
                        ip_address=payload.ip_address,
                        user_agent=payload.user_agent,
                    )
                    self._unit_of_work.collect([reset_event])

                    # Log audit event
                    await self._audit_logger.log_event(
                        event_type="password_reset_completed",
                        user_id=str(org_user.id),
                        details={
                            "action": AuditActionEnum.PASSWORD_RESET_COMPLETED,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(org_user.id),
                            "organization_id": org_user.organization_id,
                            "email": org_user.email.value,
                            "ip_address": payload.ip_address,
                        },
                    )

                    # Commit the transaction
                    # Commit happens automatically on context exit

                    self._logger.info(
                        "Password reset successfully",
                        extra={
                            "email": email,
                            "user_id": org_user.id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    return OrgUserResponseDTO.model_validate(org_user)

                except ValueError as e:
                    span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                    # Use 'unknown' for email if token validation failed (variable extracted inside try)
                    # or if e is raised before email is set.
                    # Since we validate token first, if that fails, we might not have email.
                    # However, if validate_reset_token raises AppException, it goes to outer handler usually?
                    # But here we catch ValueError. validate_reset_token raises AppException.
                    # Wait, if validate_reset_token raises AppException, it won't be caught by `except ValueError`.
                    # It will propagate up, which is fine (handled by middleware).
                    
                    # If we are here, it's likely "User not found" raised above, so we have email.
                    # But to be safe, let's handle case where email is not bound.
                    email_safe = locals().get("email", "unknown")
                    
                    self._logger.warning(
                        f"Password reset failed for {email_safe}: {str(e)}",
                        extra={"trace_id": span.get_span_context().trace_id},
                    )

                    # Create audit event for failed password reset
                    reset_event = event_password_reset_failed(
                        email=email_safe,
                        reason=str(e),
                        actor_id=None,
                        ip_address=payload.ip_address,
                        user_agent=payload.user_agent,
                    )
                    self._unit_of_work.collect([reset_event])

                    # Audit log failure
                    await self._audit_logger.log_event(
                        event_type="password_reset_failed",
                        user_id="unknown",
                        details={
                            "action": AuditActionEnum.PASSWORD_RESET_FAILED,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "email": email_safe,
                            "reason": str(e),
                            "ip_address": payload.ip_address,
                        },
                    )

                    await self._unit_of_work.commit()
                    raise
