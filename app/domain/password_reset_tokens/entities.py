"""Domain entities for password reset tokens."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class PasswordResetToken(BaseModel):
    """Password reset token entity."""

    id: Optional[int] = None
    user_type: str
    user_id: int
    email: str
    token_hash: str
    is_used: bool = False
    expires_at: datetime
    created_at: Optional[datetime] = None
    used_at: Optional[datetime] = None

    class Config:
        """Pydantic config."""

        from_attributes = True
        arbitrary_types_allowed = True
