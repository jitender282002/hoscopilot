from __future__ import annotations

from uuid import uuid4
from urllib.parse import quote_plus

import opentelemetry.trace as trace

from app.application.admin_users.dto.request.auth import GeneratePasswordResetLinkDTO
from app.core.config import Settings
from app.core.constants import ADMIN_PASSWORD_RESET_PATH
from app.core.security.password import Argon2PasswordService
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.admin_users.services.email_service import EmailService
from app.domain.auth.models.password_reset import UserType
from app.domain.auth.services.password_service import PasswordService
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.domain.shared.value_objects.email import Email
from app.infrastructure.db.repositories.auth.password_reset_repository import (
    SQLAlchemyPasswordResetRepository,
)

tracer = trace.get_tracer(__name__)


class GeneratePasswordResetLink:
    """Use case: Generate a password reset link for admin users."""

    def __init__(
        self,
        admin_user_repository: AdminUserRepository,
        password_reset_repository: SQLAlchemyPasswordResetRepository,
        email_service: EmailService,
        unit_of_work: UnitOfWork,
        password_service: PasswordService,
        password_hasher: Argon2PasswordService,
        settings: Settings,  # Injected via DI
    ) -> None:
        self._admin_user_repository = admin_user_repository
        self._password_reset_repository = password_reset_repository
        self._email_service = email_service
        self._unit_of_work = unit_of_work
        self._password_service = password_service
        self._password_hasher = password_hasher
        self._settings = settings  # Cache settings

    async def execute(
        self, email: Email, payload: GeneratePasswordResetLinkDTO
    ) -> dict:
        """
        Generate a password reset link for the specified email.

        Args:
            email: The email address of the admin user
            payload: Reset link details including base URL and reason

        Returns:
            dict: Contains status and optional reset link or error message

        Note:
            For security reasons, always return success even if email doesn't exist
            to prevent email enumeration attacks.
        """
        async with self._unit_of_work as uow:
            # 1. Find user by email
            admin_user = await self._admin_user_repository.get_by_email(email)
            if not admin_user:
                # Return success to prevent email enumeration
                return {
                    "status": "success",
                    "message": "If an account with that email exists, a password reset link has been sent.",
                }

            # 2. Generate reset token using unified service
            user_id: int = admin_user.id or 0
            plain_token, reset_token = await self._password_service.create_reset_token(
                user_type=UserType.ADMIN,
                user_id=user_id,
                email=admin_user.email,
            )

            # 3. Invalidate current password immediately by setting it to an invalid hash
            # This ensures the old password cannot be used once the reset link is sent
            invalid_password_hash = self._password_hasher.hash(str(uuid4()))
            await self._admin_user_repository.change_password(
                user_id=user_id,
                new_password=invalid_password_hash,
            )

            # 4. Generate reset URL using FRONTEND_URL from settings
            encoded_token = quote_plus(plain_token)

            # Always use FRONTEND_URL from settings for consistency
            base_url = f"{self._settings.FRONTEND_URL}{ADMIN_PASSWORD_RESET_PATH}"
            reset_url = f"{base_url.rstrip('/')}?token={encoded_token}"

            # 5. Send email
            await self._email_service.send_password_reset_email(
                str(admin_user.email), reset_url
            )

            # 6. Log audit event
            from app.domain.admin_users.events import event_password_reset_requested

            event = event_password_reset_requested(
                user=admin_user,
                actor_id=user_id,  # Actor is system or user? User triggered it.
                # ip_address/user_agent unfortunately not passed in payload/DTO here?
                # DTO has 'reset_base_url', 'reason'.
                # We should update DTO later to include context, but for now allow None.
            )
            # 6. Collect events (commit happens automatically on context exit)
            uow.collect([event])
            # span.set_attribute("admin.events_collected", True) # This line was in the instruction but not in the original context, so it's not added.

            return {
                "status": "success",
                "message": "Password reset link has been sent to your email.",
                # Include for testing/development only
                "reset_url": reset_url if self._settings.DEBUG else None,
            }
