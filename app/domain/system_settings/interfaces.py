"""System Settings Domain Repository Interfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any

from app.domain.system_settings.entities import (
    SystemSetting,
    SettingCategory,
)


class SystemSettingReader(ABC):
    """Interface for reading system settings."""

    @abstractmethod
    async def get_by_key(self, key: str) -> Optional[SystemSetting]:
        """Get a system setting by key."""
        pass

    @abstractmethod
    async def get_all_public(self) -> List[SystemSetting]:
        """Get all public system settings."""
        pass

    @abstractmethod
    async def list_by_category(
        self,
        category: SettingCategory,
        include_private: bool = False
    ) -> List[SystemSetting]:
        """List settings by category."""
        pass

    @abstractmethod
    async def search(
        self,
        query: str,
        category: Optional[SettingCategory] = None,
        include_private: bool = False
    ) -> List[SystemSetting]:
        """Search settings by key or description."""
        pass


class SystemSettingWriter(ABC):
    """Interface for writing system settings."""

    @abstractmethod
    async def create(self, setting: SystemSetting) -> SystemSetting:
        """Create a new system setting."""
        pass

    @abstractmethod
    async def update(self, setting: SystemSetting) -> SystemSetting:
        """Update an existing system setting."""
        pass

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete a system setting by key."""
        pass


class SystemSettingValidator(ABC):
    """Interface for validating system settings."""

    @abstractmethod
    async def exists_by_key(self, key: str) -> bool:
        """Check if a setting key exists."""
        pass

    @abstractmethod
    async def validate_key_uniqueness(self, key: str, exclude_id: Optional[int] = None) -> bool:
        """Validate that a setting key is unique."""
        pass


class SystemSettingRepository(
    SystemSettingReader,
    SystemSettingWriter,
    SystemSettingValidator
):
    """Combined system setting repository interface."""

    @abstractmethod
    async def list_all(
        self,
        page: int = 1,
        limit: int = 20,
        category: Optional[SettingCategory] = None,
        is_public: Optional[bool] = None,
        search: Optional[str] = None
    ) -> tuple[List[SystemSetting], int]:
        """List all settings with pagination and filtering."""
        pass

    @abstractmethod
    async def bulk_update(self, updates: Dict[str, Any], updated_by: int) -> List[SystemSetting]:
        """Update multiple settings at once."""
        pass

    @abstractmethod
    async def get_categories(self) -> List[SettingCategory]:
        """Get all available categories."""
        pass

    @abstractmethod
    async def export_settings(
        self,
        category: Optional[SettingCategory] = None,
        include_private: bool = False
    ) -> Dict[str, Any]:
        """Export settings in dictionary format."""
        pass
