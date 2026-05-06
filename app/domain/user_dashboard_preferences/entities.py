from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Optional, Dict, Any

from app.domain.enums.user_type import UserType
from app.domain.shared.mixins.timestamps import utcnow, TimestampMixin


@dataclass(frozen=True, slots=True)
class UserDashboardPreferences(TimestampMixin):
    """Domain entity for user dashboard layout preferences."""

    user_id: int
    user_type: UserType
    section_id: str
    position: int
    is_visible: bool

    id: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    configuration: Optional[Dict[str, Any]] = field(default_factory=dict)

    # Timestamps
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)

    def patch(self, **fields) -> "UserDashboardPreferences":
        """Create a new instance with updated fields (immutable update)."""
        return replace(self, updated_at=utcnow(), **fields)
