"""Notification Events Domain Entity."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.domain.shared.entities.base_entity import BaseEntity


class NotificationEvent(BaseEntity):
    """Notification Event domain entity."""

    recipient_id: str
    event_type: str
    message: str
    is_read: bool = False
    data: Optional[dict] = None
    created_at: datetime = None

    def __init__(
        self,
        recipient_id: str,
        event_type: str,
        message: str,
        is_read: bool = False,
        data: Optional[dict] = None,
    ):
        """Initialize NotificationEvent entity."""
        self.recipient_id = recipient_id
        self.event_type = event_type
        self.message = message
        self.is_read = is_read
        self.data = data or {}
        self.created_at = datetime.now(timezone.utc)
