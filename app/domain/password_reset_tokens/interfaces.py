from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

from app.domain.password_reset_tokens.entities import PasswordResetToken


class PasswordResetTokenWriter(ABC):
    """Interface for writing password reset token data."""

    @abstractmethod
    async def create(
        self,
        user_type: str,
        user_id: int,
        email: str,
        token_hash: str,
        expires_at: datetime,
    ) -> PasswordResetToken:
        """Create a new password reset token."""
        ...

    @abstractmethod
    async def mark_token_used(self, token_id: int) -> bool:
        """Mark a token as used."""
        ...

    @abstractmethod
    async def invalidate_user_tokens(self, user_type: str, user_id: int) -> int:
        """Invalidate all existing tokens for a user."""
        ...

    @abstractmethod
    async def cleanup_expired_tokens(self) -> int:
        """Delete expired tokens (cleanup job)."""
        ...


class PasswordResetTokenReader(ABC):
    """Interface for reading password reset token data."""

    @abstractmethod
    async def find_valid_token(self, token_hash: str) -> Optional[PasswordResetToken]:
        """Find a valid, unused token by hash."""
        ...


class PasswordResetTokenRepository(PasswordResetTokenWriter, PasswordResetTokenReader):
    """Combined password reset token repository interface."""
    pass
