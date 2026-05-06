"""Notifications Domain Entity."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import Field, ConfigDict

from app.domain.shared.entities.base_entity import BaseEntity


class Notification(BaseEntity):
    """Notification domain entity."""

    # Override BaseEntity.id to be UUID str
    id: Optional[str] = Field(None, description="Unique identifier (UUID)")

    user_id: int = Field(..., description="Recipient User ID (BigInt)")
    title: str
    message: str
    notification_type: str
    is_read: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Matches NotificationModel structure

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )

    def __init__(
        self,
        user_id: int,
        title: str,
        message: str,
        notification_type: str,
        is_read: bool = False,
        id: Optional[str] = None,
        created_at: Optional[datetime] = None,
    ):
        """Initialize Notification entity."""
        super().__init__(
            id=id,
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            is_read=is_read,
            created_at=created_at or datetime.now(timezone.utc)
        )
