"""Use case for super admin to send password reset invitations to org users."""

from __future__ import annotations

from uuid import uuid4
from urllib.parse import quote_plus
from typing import Any

import opentelemetry.trace as trace

from app.core.config import Settings
from app.core.constants import ORG_USER_PASSWORD_RESET_PATH
from app.core.security.password import Argon2PasswordService
from app.domain.admin_users.services.email_service import EmailService
from app.domain.auth.models.password_reset import UserType
from app.domain.auth.services.password_service import PasswordService
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.events import event_password_reset_requested
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.domain.shared.value_objects.email import Email
from app.infrastructure.org_users.repository_impl import OrgUserRepositoryImpl

tracer = trace.get_tracer(__name__)


class SendOrgUserPasswordResetUseCase:
    """
    Use case for super admin to send password reset invitations to org users.
    
    This allows super admins to:
    - Send password reset emails to org users
    - Force password resets for security/compliance
    - Handle password expiration (30-day cycle)
    """

    def __init__(
        self,
        org_user_repository: OrgUserRepositoryImpl,
        password_service: PasswordService,
        password_hasher: Argon2PasswordService,
        email_service: EmailService,
        unit_of_work: UnitOfWork,
        settings: Settings,
        logger: Any,
        audit_logger: Any,
    ) -> None:
        self._org_user_repository = org_user_repository
        self._password_service = password_service
        self._password_hasher = password_hasher
        self._email_service = email_service
        self._unit_of_work = unit_of_work
        self._settings = settings
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, 
        email: Email,
        organization_id: int | None = None,
        actor_id: int | None = None,
    ) -> dict:
        """
        Send password reset invitation to an org user.
        
        Args:
            email: Email address of the org user
            organization_id: Optional organization ID to filter users
            actor_id: ID of the admin user sending the invitation
            
        Returns:
            dict: Status and message
        """
        with tracer.start_as_current_span("admin.send_org_user_password_reset") as span:
            span.set_attribute("email", str(email))
            if organization_id:
                span.set_attribute("organization_id", organization_id)
            if actor_id:
                span.set_attribute("actor_id", actor_id)

            async with self._unit_of_work:
                # 1. Find org user(s) by email
                users = []
                if organization_id:
                    user = await self._org_user_repository.get_by_email(
                        email, organization_id=organization_id
                    )
                    if user:
                        users.append(user)
                else:
                    users = await self._org_user_repository.get_users_by_email(email)

                if not users:
                    span.set_attribute("user_found", False)
                    raise ValueError(f"Org user with email {email} not found")

                span.set_attribute("users_found_count", len(users))

                # 2. Generate password reset tokens and send emails for each user
                results = []
                for org_user in users:
                    span.set_attribute("user_id", org_user.id)
                    span.set_attribute("organization_id", org_user.organization_id)

                    # Generate password reset token
                    plain_token, token_record = await self._password_service.create_reset_token(
                        user_type=UserType.ORG_USER,
                        user_id=org_user.id,
                        email=org_user.email,
                    )

                    # Invalidate current password immediately by setting it to an invalid hash
                    # This ensures the old password cannot be used once the reset link is sent
                    invalid_password_hash = self._password_hasher.hash(str(uuid4()))
                    await self._org_user_repository.change_password(
                        user_id=org_user.id,
                        hashed_password=invalid_password_hash.value,
                    )

                    # Generate reset URL
                    encoded_token = quote_plus(plain_token)
                    # Use org frontend URL (web portal) instead of admin panel URL
                    base_url = f"{self._settings.EFFECTIVE_ORG_FRONTEND_URL}{ORG_USER_PASSWORD_RESET_PATH}"
                    reset_url = f"{base_url.rstrip('/')}?token={encoded_token}"

                    # Send email
                    email_response = await self._email_service.send_password_reset_email(
                        str(org_user.email), reset_url
                    )

                    if not email_response.success:
                        self._logger.warning(
                            f"Failed to send password reset email to {email} for user {org_user.id}: {email_response.error_message}"
                        )

                    # Create audit event
                    reset_event = event_password_reset_requested(
                        user=org_user,
                        actor_id=actor_id,  # Admin who sent the invitation
                        ip_address=None,
                        user_agent=None,
                    )
                    self._unit_of_work.collect([reset_event])

                    # Log audit event
                    await self._audit_logger.log_event(
                        event_type="password_reset_requested_by_admin",
                        user_id=str(org_user.id),
                        details={
                            "action": AuditActionEnum.PASSWORD_RESET_REQUESTED,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(org_user.id),
                            "organization_id": org_user.organization_id,
                            "email": str(org_user.email),
                            "initiated_by_admin_id": actor_id,
                            "reason": "Admin-initiated password reset invitation",
                        },
                    )

                    results.append({
                        "user_id": org_user.id,
                        "email": str(org_user.email),
                        "organization_id": org_user.organization_id,
                        "email_sent": email_response.success,
                    })

                span.set_status(trace.Status(trace.StatusCode.OK))
                return {
                    "status": "success",
                    "message": f"Password reset invitation(s) sent to {len(results)} user(s).",
                    "users": results,
                    "reset_url": reset_url if self._settings.DEBUG else None,  # Include for testing only
                }




