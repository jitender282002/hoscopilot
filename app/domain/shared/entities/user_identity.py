"""Shared UserIdentity entity used across multiple domains."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from app.core.models.token import TokenPayload
from app.domain.enums.user_type import UserType


@dataclass(frozen=True)
class UserIdentity:
    """User identity entity for authentication purposes.

    This entity is shared across multiple domains (auth, security, etc.)
    and represents the basic identity information needed for authentication
    and authorization operations.
    """
    id: str
    email: str
    role: str
    user_type: UserType
    org_id: Optional[int] = None
    is_active: bool = True
    last_login_at: Optional[str] = None

    @classmethod
    def from_token_payload(cls, payload: TokenPayload) -> UserIdentity:
        """Create UserIdentity from TokenPayload."""
        return cls(
            id=payload.sub,
            email=payload.email,
            role=payload.role,
            user_type=UserType(payload.user_type),
            org_id=payload.org_id,
        )
