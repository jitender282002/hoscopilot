"""Notifications Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.notifications.entities import Notification


class NotificationsRepositoryInterface(ABC):
    """Repository interface for notifications."""

    @abstractmethod
    async def create(self, notification: Notification) -> Notification:
        """Create a new notification."""
        pass

    @abstractmethod
    async def get_by_id(self, notification_id: str) -> Optional[Notification]:
        """Get notification by ID."""
        pass

    @abstractmethod
    async def find_by_user_id(self, user_id: str) -> List[Notification]:
        """Find notifications by user ID."""
        pass

    @abstractmethod
    async def find_unread(self, user_id: str) -> List[Notification]:
        """Find unread notifications for user."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[Notification]:
        """List all notifications with pagination."""
        pass

    @abstractmethod
    async def update(self, notification: Notification) -> Notification:
        """Update an existing notification."""
        pass

    @abstractmethod
    async def delete(self, notification_id: str) -> bool:
        """Delete a notification."""
        pass
