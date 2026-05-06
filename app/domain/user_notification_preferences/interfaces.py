from abc import ABC, abstractmethod
from typing import Optional

from app.domain.enums.user_type import UserType
from app.domain.user_notification_preferences.entities import UserNotificationPreferences


class UserNotificationPreferencesRepositoryInterface(ABC):
    """Repository interface for user notification preferences."""

    @abstractmethod
    async def get_by_user(
        self, user_id: int, user_type: UserType
    ) -> Optional[UserNotificationPreferences]:
        """Get notification preferences for a user."""
        pass

    @abstractmethod
    async def upsert(
        self, preference: UserNotificationPreferences
    ) -> UserNotificationPreferences:
        """Create or update notification preferences."""
        pass
