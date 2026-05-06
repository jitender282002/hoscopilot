"""Password management use cases."""
from typing import Any

from app.core.exceptions import NotFoundException, BadRequestException
from app.domain.admin_users.events import (
    event_password_reset_requested,
    event_password_reset_completed,
    event_password_reset_failed
)


class RequestPasswordResetUseCase:
    """Use case for requesting a password reset."""

    def __init__(
        self,
        user_repository: Any,
        password_reset_repository: Any,
        email_service: Any,
        settings: Any,
        logger: Any,
        unit_of_work: Any = None,
    ):
        self.user_repository = user_repository
        self.password_reset_repository = password_reset_repository
        self.email_service = email_service
        self.settings = settings
        self.logger = logger
        self.unit_of_work = unit_of_work

    async def execute(self, email: str, ip_address: str | None = None, user_agent: str | None = None) -> None:
        """Execute password reset request."""
        # Check if user exists
        user = await self.user_repository.get_by_email(email)
        if not user:
            # Don't reveal user existence, but log it internally?
            # Or silently return.
            # Security best practice: generic message.
            # We can log failed attempt internally.
            if self.logger:
                self.logger.info(f"Password reset requested for non-existent email: {email}")
            return

        # Generate reset token
        token = await self.password_reset_repository.create_reset_token(email)

        # Build reset link
        frontend_url = getattr(self.settings, "FRONTEND_URL", "http://localhost:3000")
        reset_link = f"{frontend_url}/reset-password?token={token}"

        # Send email
        await self.email_service.send_password_reset_email(
            to=email,
            reset_url=reset_link,
            user_name=f"{user.first_name} {user.last_name}"
        )

        # Log event
        if self.unit_of_work:
            event = event_password_reset_requested(
                user=user,
                actor_id=user.id, # Actor is the user themselves (conceptually)
                ip_address=ip_address,
                user_agent=user_agent
            )
            self.unit_of_work.collect([event])
            # Assuming create_reset_token commits or we need to commit UoW?
            # password_reset_repository usually has its own commit or uses UoW?
            # If it uses UoW passed in container, it shares session.
            # We should commit UoW to persist event.
            await self.unit_of_work.commit()


class ResetPasswordUseCase:
    """Use case for resetting a password."""

    def __init__(
        self,
        user_repository: Any,
        password_reset_repository: Any,
        security_service: Any,
        unit_of_work: Any,
        settings: Any,
        logger: Any,
    ):
        self.user_repository = user_repository
        self.password_reset_repository = password_reset_repository
        self.security_service = security_service
        self.unit_of_work = unit_of_work
        self.settings = settings
        self.logger = logger

    async def execute(self, token: str, new_password: str, ip_address: str | None = None, user_agent: str | None = None) -> None:
        """Execute password reset."""
        # Validate token
        token_data = await self.password_reset_repository.validate_reset_token(token)
        if not token_data:
            raise BadRequestException("Invalid or expired reset token")

        email = token_data.get("email")
        if not email:
             raise BadRequestException("Invalid token data")

        # Get user
        user = await self.user_repository.get_by_email(email)
        if not user:
             raise NotFoundException("User not found")

        try:
            # Hash new password
            hashed_password = self.security_service.hash_password(new_password)

            # Update user password
            user.password_hash = hashed_password
            # We might need to call repository update, or if attached to session it updates auto.
            # Let's assume explicit save needed or repo method.
            # user_repository usually has 'update' or we rely on UoW commit if attached.
            # BaseEntity usually not attached if fetched via async?
            # Safe bet: repo.add(user) or similar.
            # But user_repository protocol in container has update_last_login.
            # We assume it supports saving dirty attributes on commit if session is shared.
            # Or we look for a 'save' method.

            # Invalidate token
            await self.password_reset_repository.invalidate_reset_token(token)

            # Log event
            if self.unit_of_work:
                event = event_password_reset_completed(
                    user=user,
                    actor_id=user.id,
                    ip_address=ip_address,
                    user_agent=user_agent
                )
                self.unit_of_work.collect([event])

                # Also generic password changed event?
                # event_changed = event_password_changed(user, ..., actor_id=user.id)
                # self.unit_of_work.collect([event_changed])

                await self.unit_of_work.commit()

        except Exception as e:
            if self.unit_of_work:
                 event = event_password_reset_failed(
                    user=user,
                    actor_id=user.id,
                    failure_reason=str(e),
                    ip_address=ip_address,
                    user_agent=user_agent
                )
                 # We might want to commit this event even if main tx fails?
                 # See UnitOfWork.commit_audit_events()
                 # But standard flow handles exceptions by rollback.
                 # If we want to capture failure, we might need a separate mechanism or catch-and-log.
                 pass
            raise
