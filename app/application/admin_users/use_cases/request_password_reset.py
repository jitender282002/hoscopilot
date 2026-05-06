from __future__ import annotations

from uuid import uuid4
from typing import Any
from urllib.parse import quote_plus

import opentelemetry.trace as trace

from app.application.admin_users.dto.request.auth import RequestPasswordResetDTO
from app.core.config import Settings
from app.core.security.password import Argon2PasswordService
from app.domain.admin_users.events import event_password_reset_requested
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.admin_users.services.email_service import EmailService
from app.domain.auth.models.password_reset import UserType
from app.domain.auth.services.password_service import PasswordService
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class RequestPasswordResetUseCase:
    """
    Use case for requesting a password reset for admin users.

    Handles:
    - Email validation
    - Password reset token generation
    - Email sending
    - Security (rate limiting, etc.)
    """

    def __init__(
        self,
        repository: AdminUserRepository,
        password_service: PasswordService,
        password_hasher: Argon2PasswordService,
        email_service: EmailService,
        unit_of_work: UnitOfWork,
        settings: Settings,
        logger: Any,
        audit_logger: Any,
    ) -> None:
        self._repository = repository
        self._password_service = password_service
        self._password_hasher = password_hasher
        self._email_service = email_service
        self._unit_of_work = unit_of_work
        self._settings = settings
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, payload: RequestPasswordResetDTO, reset_base_url: str
    ) -> dict:
        """
        Request a password reset for the specified email.

        Args:
            payload: RequestPasswordResetDTO containing email and optional recaptcha
            reset_base_url: Base URL for the password reset page

        Returns:
            dict: Success message (always returns success for security)

        Raises:
            ValueError: If validation fails
        """
        with tracer.start_as_current_span("admin_users.request_password_reset") as span:
            span.set_attribute("email", payload.email)
            span.set_attribute("ip_address", payload.ip_address or "unknown")

            self._logger.info(
                "Password reset requested",
                extra={
                    "email": payload.email,
                    "ip_address": payload.ip_address,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    # 1. Find admin user by email (don't reveal if not found for security)
                    admin_user = await self._repository.get_by_email(payload.email)

                    if admin_user:
                        span.set_attribute("user_found", True)
                        span.set_attribute("user_id", admin_user.id)

                        # 2. Generate a secure password reset token using unified service
                        (
                            plain_token,
                            token_record,
                        ) = await self._password_service.create_reset_token(
                            user_type=UserType.ADMIN,
                            user_id=admin_user.id,
                            email=admin_user.email,
                        )

                        # 3. Invalidate current password immediately by setting it to an invalid hash
                        # This ensures the old password cannot be used once the reset link is sent
                        invalid_password_hash = self._password_hasher.hash(str(uuid4()))
                        await self._repository.change_password(
                            user_id=admin_user.id,
                            new_password=invalid_password_hash,
                        )

                        # 4. Create audit event for password reset request
                        reset_event = event_password_reset_requested(
                            user=admin_user,
                            actor_id=admin_user.id,  # Self-initiated password reset
                            ip_address=payload.ip_address,
                            user_agent=payload.user_agent,
                        )
                        uow.collect([reset_event])

                        # Log audit event
                        await self._audit_logger.log_event(
                            event_type="admin_password_reset_requested",
                            user_id=str(admin_user.id),
                            details={
                                "action": AuditActionEnum.PASSWORD_RESET_REQUESTED,
                                "target_type": AuditTargetTypeEnum.ADMIN_USER,
                                "resource_id": str(admin_user.id),
                                "ip_address": payload.ip_address,
                                "user_agent": payload.user_agent,
                            },
                        )

                        # 5. Create reset URL with token and email
                        reset_url = (
                            f"{reset_base_url.rstrip('/')}"
                            f"?token={quote_plus(plain_token)}"
                            f"&email={quote_plus(str(admin_user.email))}"  # Convert Email VO to string
                        )
                        # 6. Send password reset email
                        await self._email_service.send_password_reset_email(
                            email=str(admin_user.email),
                            reset_url=reset_url,
                        )

                        # Commit happens automatically on context exit

                        self._logger.info(
                            "Password reset email sent",
                            extra={
                                "user_id": admin_user.id,
                                "trace_id": span.get_span_context().trace_id,
                            },
                        )
                    else:
                        span.set_attribute("user_found", False)
                        self._logger.info(
                            "Password reset requested for non-existent email",
                            extra={
                                "email": payload.email,
                                "trace_id": span.get_span_context().trace_id,
                            },
                        )

                    span.set_status(trace.Status(trace.StatusCode.OK))

                    # Always return success to prevent email enumeration
                    return {
                        "message": "If an account with that email exists, a password reset link has been sent."
                    }
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(f"Password reset request failed: {str(e)}")
                raise
