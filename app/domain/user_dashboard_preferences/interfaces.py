"""User Dashboard Preferences Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.user_dashboard_preferences.entities import UserDashboardPreferences
from app.domain.enums.user_type import UserType


class UserDashboardPreferencesRepositoryInterface(ABC):
    """Repository interface for user dashboard preferences."""

    @abstractmethod
    async def create(self, preference: UserDashboardPreferences) -> UserDashboardPreferences:
        """Create a new dashboard preference."""
        pass

    @abstractmethod
    async def get_by_id(self, preference_id: int) -> Optional[UserDashboardPreferences]:
        """Get dashboard preference by ID."""
        pass

    @abstractmethod
    async def get_by_user_and_section(
        self, user_id: int, user_type: UserType, section_id: str
    ) -> Optional[UserDashboardPreferences]:
        """Get dashboard preference by user and section."""
        pass

    @abstractmethod
    async def find_by_user(
        self, user_id: int, user_type: UserType
    ) -> List[UserDashboardPreferences]:
        """Find all dashboard preferences for a user."""
        pass

    @abstractmethod
    async def update(self, preference: UserDashboardPreferences) -> UserDashboardPreferences:
        """Update an existing dashboard preference."""
        pass

    @abstractmethod
    async def upsert(self, preference: UserDashboardPreferences) -> UserDashboardPreferences:
        """Create or update a dashboard preference."""
        pass

    @abstractmethod
    async def delete(self, preference_id: int) -> bool:
        """Delete a dashboard preference."""
        pass

    @abstractmethod
    async def delete_by_user_and_section(
        self, user_id: int, user_type: UserType, section_id: str
    ) -> bool:
        """Delete a dashboard preference by user and section."""
        pass

    @abstractmethod
    async def bulk_upsert(
        self, preferences: List[UserDashboardPreferences]
    ) -> List[UserDashboardPreferences]:
        """Bulk create or update dashboard preferences."""
        pass
