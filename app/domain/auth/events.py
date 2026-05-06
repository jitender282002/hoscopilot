"""Domain events for password reset tokens."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.shared.events import DomainEvent


@dataclass(frozen=True)
class PasswordResetTokenCreated(DomainEvent):
    """Event raised when a new password reset token is created."""

    token_id: int
    user_type: str
    user_id: int
    email: str
    expires_at: datetime


@dataclass(frozen=True)
class PasswordResetTokenUsed(DomainEvent):
    """Event raised when a password reset token is used."""

    token_id: int
    user_type: str
    user_id: int
    used_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class PasswordResetTokensInvalidated(DomainEvent):
    """Event raised when all tokens for a user are invalidated."""

    user_type: str
    user_id: int
    count: int
    invalidated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class ExpiredTokensCleaned(DomainEvent):
    """Event raised when expired tokens are cleaned up."""

    count: int
    cleaned_at: datetime = field(default_factory=datetime.utcnow)
