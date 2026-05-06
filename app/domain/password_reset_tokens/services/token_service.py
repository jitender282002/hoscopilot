"""Service for password reset token operations."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from app.domain.password_reset_tokens.entities import PasswordResetToken
from app.domain.password_reset_tokens.exceptions import (
    TokenExpiredError,
    TokenAlreadyUsedError,
    InvalidTokenError,
)
from app.domain.password_reset_tokens.interfaces import PasswordResetTokenRepository


class PasswordResetTokenService:
    """Service for password reset token operations."""

    def __init__(
        self,
        repository: PasswordResetTokenRepository,
        token_expiry_minutes: int = 30,
    ) -> None:
        """Initialize the service.

        Args:
            repository: The password reset token repository
            token_expiry_minutes: Number of minutes until token expires
        """
        self.repository = repository
        self.token_expiry_minutes = token_expiry_minutes

    async def generate_token(
        self,
        user_type: str,
        user_id: int,
        email: str,
        session=None,
    ) -> tuple[str, PasswordResetToken]:
        """Generate a new password reset token.

        Args:
            user_type: Type of user (e.g., 'admin', 'org_user')
            user_id: ID of the user
            email: User's email address
            session: Optional database session

        Returns:
            Tuple of (plaintext_token, token_entity)
        """
        # Generate a secure random token
        plaintext_token = secrets.token_urlsafe(32)
        token_hash = self._hash_token(plaintext_token)

        # Set token expiration
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=self.token_expiry_minutes
        )

        # Create and save the token
        token = await self.repository.create(
            user_type=user_type,
            user_id=user_id,
            email=email,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        return plaintext_token, token

    async def validate_token(
        self,
        token: str,
        session=None,
    ) -> PasswordResetToken:
        """Validate a password reset token.

        Args:
            token: The plaintext token to validate
            session: Optional database session

        Returns:
            The token entity if valid

        Raises:
            InvalidTokenError: If the token is invalid
            TokenExpiredError: If the token has expired
            TokenAlreadyUsedError: If the token has already been used
        """
        token_hash = self._hash_token(token)
        token_entity = await self.repository.find_valid_token(
            token_hash, session=session
        )

        if not token_entity:
            raise InvalidTokenError("Invalid or expired token")

        if token_entity.is_used:
            raise TokenAlreadyUsedError("This token has already been used")

        if token_entity.expires_at < datetime.now(timezone.utc):
            raise TokenExpiredError("Token has expired")

        return token_entity

    async def mark_token_used(
        self,
        token_id: int,
        session=None,
    ) -> bool:
        """Mark a token as used.

        Args:
            token_id: ID of the token to mark as used
            session: Optional database session

        Returns:
            bool: True if the token was marked as used, False otherwise
        """
        return await self.repository.mark_token_used(token_id)

    @staticmethod
    def _hash_token(token: str) -> str:
        """Hash a token for storage.

        In a real implementation, this would use a proper hashing algorithm.
        For now, we'll just return the token as-is.
        """
        return token
