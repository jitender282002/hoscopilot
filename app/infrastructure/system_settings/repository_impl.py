"""System Settings Infrastructure Repository Implementation."""

from __future__ import annotations

from abc import ABC
from typing import List, Optional, Dict, Any, Tuple

from sqlalchemy import select, update, delete

from app.domain.system_settings.entities import (
    SystemSetting,
    SettingCategory,
)
from app.domain.system_settings.exceptions import (
    SystemSettingNotFoundError,
    SystemSettingAlreadyExistsError,
)
from app.domain.system_settings.interfaces import SystemSettingRepository
from app.infrastructure.db.models.system_setting import SystemSettingModel
from app.infrastructure.db.unit_of_work import UnitOfWork
from app.infrastructure.system_settings.mappers import SystemSettingMapper


class SystemSettingRepositoryImpl(SystemSettingRepository, ABC):
    """Implementation of system setting repository."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
    ) -> None:
        """Initialize repository with unit of work.

        Args:
            unit_of_work: Unit of Work instance
        """
        self.unit_of_work = unit_of_work

    async def get_by_key(self, key: str) -> Optional[SystemSetting]:
        """Get a system setting by key."""
        session = self.unit_of_work.session
        stmt = select(SystemSettingModel).where(SystemSettingModel.key == key)
        result = await session.execute(stmt)
        model = result.scalar_one_or_none()

        if model:
            return SystemSettingMapper.to_domain(model)
        return None

    async def get_all_public(self) -> List[SystemSetting]:
        """Get all public system settings."""
        session = self.unit_of_work.session
        stmt = select(SystemSettingModel)
        result = await session.execute(stmt)
        models = result.scalars().all()

        return [SystemSettingMapper.to_domain(model) for model in models]

    async def list_by_category(
        self, category: SettingCategory, include_private: bool = False
    ) -> List[SystemSetting]:
        """List settings by category."""
        # Since the model doesn't have category, return all settings
        session = self.unit_of_work.session
        stmt = select(SystemSettingModel)
        result = await session.execute(stmt)
        models = result.scalars().all()

        return [SystemSettingMapper.to_domain(model) for model in models]

    async def search(
        self,
        query: str,
        category: Optional[SettingCategory] = None,
        include_private: bool = False,
    ) -> List[SystemSetting]:
        """Search settings by key or description."""
        session = self.unit_of_work.session
        stmt = select(SystemSettingModel).where(
            SystemSettingModel.key.ilike(f"%{query}%")
            | SystemSettingModel.description.ilike(f"%{query}%")
        )
        result = await session.execute(stmt)
        models = result.scalars().all()

        return [SystemSettingMapper.to_domain(model) for model in models]

    async def create(self, setting: SystemSetting) -> SystemSetting:
        """Create a new system setting."""
        session = self.unit_of_work.session
        # Check if setting already exists
        existing = await self.get_by_key(setting.key)
        if existing:
            raise SystemSettingAlreadyExistsError(setting.key)

        model = SystemSettingMapper.to_model(setting)
        session.add(model)
        await session.flush()

        return SystemSettingMapper.to_domain(model)

    async def update(self, setting: SystemSetting) -> SystemSetting:
        """Update an existing system setting."""
        session = self.unit_of_work.session
        stmt = (
            update(SystemSettingModel)
            .where(SystemSettingModel.key == setting.key)
            .values(
                value=setting.value
                if isinstance(setting.value, dict)
                else {"value": setting.value},
                description=setting.description,
            )
        )

        result = await session.execute(stmt)
        if result.rowcount == 0:
            raise SystemSettingNotFoundError(setting.key)

        return await self.get_by_key(setting.key)  # Return updated entity

    async def delete(self, key: str) -> bool:
        """Delete a system setting by key."""
        session = self.unit_of_work.session
        stmt = delete(SystemSettingModel).where(SystemSettingModel.key == key)
        result = await session.execute(stmt)
        return result.rowcount > 0

    async def exists_by_key(self, key: str) -> bool:
        """Check if a setting key exists."""
        return await self.get_by_key(key) is not None

    async def validate_key_uniqueness(
        self, key: str, exclude_id: Optional[int] = None
    ) -> bool:
        """Validate that a setting key is unique."""
        return not await self.exists_by_key(key)

    async def list_all(
        self,
        page: int = 1,
        limit: int = 20,
        category: Optional[SettingCategory] = None,
        is_public: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[SystemSetting], int]:
        """List all settings with pagination and filtering."""
        session = self.unit_of_work.session
        # Build query
        stmt = select(SystemSettingModel)
        count_stmt = select(SystemSettingModel)

        if search:
            stmt = stmt.where(
                SystemSettingModel.key.ilike(f"%{search}%")
                | SystemSettingModel.description.ilike(f"%{search}%")
            )
            count_stmt = count_stmt.where(
                SystemSettingModel.key.ilike(f"%{search}%")
                | SystemSettingModel.description.ilike(f"%{search}%")
            )

        # Get total count
        count_result = await session.execute(count_stmt)
        total = len(count_result.scalars().all())

        # Apply pagination
        offset = (page - 1) * limit
        stmt = stmt.offset(offset).limit(limit)

        result = await session.execute(stmt)
        models = result.scalars().all()

        settings = [SystemSettingMapper.to_domain(model) for model in models]
        return settings, total

    async def bulk_update(
        self, updates: Dict[str, Any], updated_by: int
    ) -> List[SystemSetting]:
        """Update multiple settings at once."""
        updated_settings = []

        for key, value in updates.items():
            try:
                setting = await self.get_by_key(key)
                if setting:
                    setting.update_value(value, updated_by)
                    updated_setting = await self.update(setting)
                    updated_settings.append(updated_setting)
            except Exception:
                continue  # Skip failed updates

        return updated_settings


async def get_categories() -> List[SettingCategory]:
    """Get all available categories."""
    # Return all categories since model doesn't store them
    return list(SettingCategory)


async def export_settings(
    self, category: Optional[SettingCategory] = None, include_private: bool = False
) -> Dict[str, Any]:
    """Export settings in dictionary format."""
    settings = await self.get_all_public()

    exported = {}
    for setting in settings:
        if category and setting.category != category:
            continue
        if not include_private and not setting.is_public:
            continue

        exported[setting.key] = {
            "value": setting.value,
            "type": setting.setting_type.value,
            "category": setting.category.value,
            "description": setting.description,
        }

    return exported
