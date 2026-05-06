from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Optional

from app.domain.enums.user_type import UserType
from app.domain.shared.mixins.timestamps import utcnow, TimestampMixin


@dataclass(frozen=True)
class UserNotificationPreferences(TimestampMixin):
    """User-specific notification preferences entity."""

    user_id: int
    user_type: UserType
    send_to_dashboard: bool = True
    
    # Future scope fields
    send_to_email: Optional[bool] = None
    denial_trend_enabled: Optional[bool] = None
    cash_flow_enabled: Optional[bool] = None
    
    id: Optional[int] = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)

    def patch(self, **fields) -> "UserNotificationPreferences":
        """Return a new instance with updated fields."""
        return replace(self, **fields, updated_at=utcnow())
