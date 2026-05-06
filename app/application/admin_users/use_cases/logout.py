"""Logout Use Case for Admin Users."""
from typing import Optional

from loguru import logger

from app.domain.auth.services.token_service import TokenService


class LogoutDTO:
    """DTO for logout request."""

    def __init__(self, token: Optional[str] = None):
        self.token = token


class LogoutResponseDTO:
    """Response DTO for logout."""

    def __init__(self, message: str, success: bool = True):
        self.message = message
        self.success = success


class AdminLogoutUseCase:
    """Use case for admin user logout."""

    def __init__(
        self,
        token_service: TokenService,
    ):
        self._token_service = token_service

    async def execute(self, dto: LogoutDTO, user_id: int) -> LogoutResponseDTO:
        """Execute logout flow.

        Args:
            dto: Logout request data
            user_id: ID of the user logging out

        Returns:
            Response with success message
        """
        logger.info(f"Processing logout for admin user ID: {user_id}")

        if dto.token:
            # Invalidate the specific token
            await self._token_service.revoke_token(dto.token)
            logger.info(f"Token revoked for admin user ID: {user_id}")

        # Note: In a JWT-based system, logout is primarily client-side
        # The client should remove the token from storage
        # Optionally, we can maintain a token blacklist for extra security

        return LogoutResponseDTO(
            message="Successfully logged out",
            success=True,
        )
