"""Notification Events Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.notifications.events import NotificationEvent


class NotificationEventsRepositoryInterface(ABC):
    """Repository interface for notification events."""

    @abstractmethod
    async def create(self, event: NotificationEvent) -> NotificationEvent:
        """Create a new notification event."""
        pass

    @abstractmethod
    async def get_by_id(self, event_id: str) -> Optional[NotificationEvent]:
        """Get notification event by ID."""
        pass

    @abstractmethod
    async def find_by_recipient_id(self, recipient_id: str) -> List[NotificationEvent]:
        """Find notification events by recipient ID."""
        pass

    @abstractmethod
    async def find_unread_events(self, recipient_id: str) -> List[NotificationEvent]:
        """Find unread notification events for recipient."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[NotificationEvent]:
        """List all notification events with pagination."""
        pass

    @abstractmethod
    async def update(self, event: NotificationEvent) -> NotificationEvent:
        """Update an existing notification event."""
        pass

    @abstractmethod
    async def delete(self, event_id: str) -> bool:
        """Delete a notification event."""
        pass
