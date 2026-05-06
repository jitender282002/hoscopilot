from abc import ABC, abstractmethod
from typing import Optional

from app.domain.auth.models.password_reset import PasswordResetToken, UserType


class PasswordResetRepository(ABC):
    @abstractmethod
    async def create(self, token: PasswordResetToken) -> PasswordResetToken:
        """Create a new password reset token."""
        pass

    @abstractmethod
    async def get_by_token(self, token_hash: str) -> Optional[PasswordResetToken]:
        """Get token by its hash if valid and not expired."""
        pass

    @abstractmethod
    async def mark_used(self, token_id: int) -> None:
        """Mark a token as used."""
        pass

    @abstractmethod
    async def invalidate_user_tokens(self, user_type: UserType, user_id: int) -> None:
        """Invalidate all active tokens for a user."""
        pass
