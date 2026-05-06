"""Auth domain entities."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from app.domain.shared.entities.user_identity import UserIdentity


@dataclass(frozen=True)
class TokenPair:
    """Token pair containing access and refresh tokens."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: Optional[int] = None


# Re-export UserIdentity for convenience
__all__ = ["TokenPair", "UserIdentity"]
