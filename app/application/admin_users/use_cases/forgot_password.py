"""Forgot Password Use Case."""
from loguru import logger

from app.core.config import Settings
from app.core.constants import ADMIN_PASSWORD_RESET_PATH
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.auth.models.password_reset import UserType
from app.domain.auth.services.password_service import PasswordService
from app.infrastructure.email.email_service import EmailService


class ForgotPasswordDTO:
    """DTO for forgot password request."""

    def __init__(self, email: str):
        self.email = email


class ForgotPasswordResponseDTO:
    """Response DTO for forgot password."""

    def __init__(self, message: str, email: str):
        self.message = message
        self.email = email


class AdminForgotPasswordUseCase:
    """Use case for admin user forgot password."""

    def __init__(
        self,
        admin_user_repository: AdminUserRepository,
        password_service: PasswordService,
        email_service: EmailService,
        frontend_url: str = "https://admin.acuron.ai",
    ):
        self._admin_user_repository = admin_user_repository
        self._password_service = password_service
        self._email_service = email_service
        self._frontend_url = frontend_url

    async def execute(self, dto: ForgotPasswordDTO) -> ForgotPasswordResponseDTO:
        """Execute forgot password flow.

        Args:
            dto: Forgot password request data

        Returns:
            Response with success message

        Note:
            For security, we always return success even if email doesn't exist
        """
        logger.info(f"Processing forgot password request for email: {dto.email}")

        # Find user by email
        admin_user = await self._admin_user_repository.find_by_email(dto.email)

        if admin_user:
            # Only send email if user exists
            logger.info(f"Admin user found with ID: {admin_user.id}")

            # Create password reset token
            plain_token, token_record = await self._password_service.create_reset_token(
                user_type=UserType.ADMIN,
                user_id=admin_user.id,
                email=admin_user.email,
            )

            # Generate reset URL
            reset_url = f"{self._frontend_url}{ADMIN_PASSWORD_RESET_PATH}?token={plain_token}"

            # Send password reset email
            await self._email_service.send_password_reset_email(
                email=admin_user.email,
                reset_url=reset_url,
            )

            logger.info(f"Password reset email sent to: {dto.email}")
        else:
            # User not found - log but don't reveal this to caller
            logger.warning(f"Forgot password requested for non-existent email: {dto.email}")

        # Always return success for security (don't reveal if email exists)
        return ForgotPasswordResponseDTO(
            message="If an account with that email exists, a password reset link has been sent.",
            email=dto.email,
        )
