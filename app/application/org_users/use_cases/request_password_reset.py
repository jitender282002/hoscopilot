from __future__ import annotations

from uuid import uuid4
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote_plus

import opentelemetry.trace as trace

from app.application.org_users.dto.request.password_reset import RequestPasswordResetDTO
from app.application.org_users.dto.response.org_user_response import (
    PasswordResetResponseDTO,
)
from app.core.security.password import Argon2PasswordService
from app.domain.admin_users.services.email_service import EmailService
from app.domain.auth.models.password_reset import UserType
from app.domain.auth.services.password_service import PasswordService
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.events import event_password_reset_requested
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.org_users.repository_impl import OrgUserRepositoryImpl

tracer = trace.get_tracer(__name__)


class RequestPasswordResetUseCase:
    """
    Use case for requesting a password reset for org users.

    Handles:
    - Email validation
    - Password reset token generation
    - Email sending
    - Security (rate limiting, etc.)
    """

    def __init__(
        self,
        repository: OrgUserRepositoryImpl,
        password_service: PasswordService,
        password_hasher: Argon2PasswordService,
        email_service: EmailService,
        unit_of_work: UnitOfWork,
        logger: Any,
        audit_logger: Any,
    ) -> None:
        self._repository = repository
        self._password_service = password_service
        self._password_hasher = password_hasher
        self._email_service = email_service
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, payload: RequestPasswordResetDTO, reset_base_url: str
    ) -> PasswordResetResponseDTO:
        """
        Request a password reset for the specified email.
        """
        with tracer.start_as_current_span("org_users.request_password_reset") as span:
            span.set_attribute("email", payload.email)
            if payload.organization_id:
                span.set_attribute("organization_id", payload.organization_id)
            if payload.ip_address:
                span.set_attribute("ip_address", payload.ip_address)

            self._logger.info(
                "Password reset requested",
                extra={
                    "email": payload.email,
                    "ip_address": payload.ip_address,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            async with self._unit_of_work:
                # 1. Find org user(s) by email
                users = []
                if payload.organization_id:
                    user = await self._repository.get_by_email(
                        payload.email, organization_id=payload.organization_id
                    )
                    if user:
                        users.append(user)
                else:
                    users = await self._repository.get_users_by_email(payload.email)

                if users:
                    span.set_attribute("users_found_count", len(users))
                    
                    for org_user in users:
                        span.set_attribute("user_id", org_user.id)
                        span.set_attribute("organization_id", org_user.organization_id)

                        # 2. Generate password reset token using unified service
                        (
                            plain_token,
                            token_record,
                        ) = await self._password_service.create_reset_token(
                            user_type=UserType.ORG_USER,
                            user_id=org_user.id,
                            email=payload.email,
                        )

                        # 3. Invalidate current password immediately by setting it to an invalid hash
                        # This ensures the old password cannot be used once the reset link is sent
                        invalid_password_hash = self._password_hasher.hash(str(uuid4()))
                        await self._repository.change_password(
                            user_id=org_user.id,
                            hashed_password=invalid_password_hash.value,
                        )

                        # 4. Create audit event for password reset request
                        reset_event = event_password_reset_requested(
                            user=org_user,
                            actor_id=None,  # Self-initiated password reset
                            ip_address=payload.ip_address,
                            user_agent=payload.user_agent,
                        )
                        self._unit_of_work.collect([reset_event])

                        # Log audit event
                        await self._audit_logger.log_event(
                            event_type="password_reset_requested",
                            user_id=str(org_user.id),
                            details={
                                "action": AuditActionEnum.PASSWORD_RESET_REQUESTED,  # Correct action enum
                                "target_type": AuditTargetTypeEnum.ORG_USER,
                                "resource_id": str(org_user.id),
                                "organization_id": org_user.organization_id,
                                "email": payload.email,
                                "ip_address": payload.ip_address,
                            },
                        )

                        # 5. URL encode the token and send password reset email
                        encoded_token = quote_plus(plain_token)
                        reset_url = f"{reset_base_url}?token={encoded_token}"
                        
                        # Note: If multiple emails are sent, the user will receive multiple.
                        # Ideally the email template should mention the Organization Name.
                        email_response = (
                            await self._email_service.send_password_reset_email(
                                payload.email, reset_url
                            )
                        )

                        if not email_response.success:
                            self._logger.warning(
                                f"Failed to send password reset email to {payload.email} for user {org_user.id}: {email_response.error_message}"
                            )
                            # Continue with success logic

                    # 6. Commit happens on exit
                else:
                    span.set_attribute("user_found", False)
                    # Log audit event for failed attempt (unknown user)
                    await self._audit_logger.log_event(
                        event_type="password_reset_requested_failed",
                        user_id="unknown",
                        details={
                            "action": AuditActionEnum.PASSWORD_RESET_REQUESTED,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "email": payload.email,
                            "reason": "User not found",
                            "ip_address": payload.ip_address,
                        },
                    )

                # 6. Always return success response for security
                span.set_status(trace.Status(trace.StatusCode.OK))
                return PasswordResetResponseDTO(
                    success=True,
                    message="If an account with that email exists, a password reset link has been sent.",
                    email=payload.email,
                    timestamp=datetime.now(timezone.utc),
                )
