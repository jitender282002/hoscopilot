"""User Dashboard Preferences Repository Implementation."""
from __future__ import annotations

from abc import ABC
from typing import Optional, List

from sqlalchemy import select, and_, delete

from app.domain.user_dashboard_preferences.entities import UserDashboardPreferences
from app.domain.user_dashboard_preferences.interfaces import UserDashboardPreferencesRepositoryInterface
from app.domain.enums.user_type import UserType
from app.infrastructure.db.models.user_dashboard_preferences import UserDashboardPreferencesModel
from app.infrastructure.user_dashboard_preferences.mapper import UserDashboardPreferencesMapper
from app.infrastructure.db.unit_of_work import UnitOfWork


class UserDashboardPreferencesRepositoryImpl(
    UserDashboardPreferencesRepositoryInterface, ABC
):
    """User Dashboard Preferences repository implementation using SQLAlchemy with Unit of Work."""

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work
        self.model = UserDashboardPreferencesModel

    async def create(self, preference: UserDashboardPreferences) -> UserDashboardPreferences:
        """Create a new dashboard preference."""
        session = self.unit_of_work.session
        model = UserDashboardPreferencesMapper.to_model(preference)
        session.add(model)
        await session.flush()
        await session.refresh(model)
        return UserDashboardPreferencesMapper.to_domain(model)

    async def get_by_id(self, preference_id: int) -> Optional[UserDashboardPreferences]:
        """Get dashboard preference by ID."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(self.model).where(self.model.id == preference_id)
        )
        model = result.scalar_one_or_none()
        return UserDashboardPreferencesMapper.to_domain(model) if model else None

    async def get_by_user_and_section(
        self, user_id: int, user_type: UserType, section_id: str
    ) -> Optional[UserDashboardPreferences]:
        """Get dashboard preference by user and section."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(self.model).where(
                and_(
                    self.model.user_id == user_id,
                    self.model.user_type == user_type.value,
                    self.model.section_id == section_id,
                )
            )
        )
        model = result.scalar_one_or_none()
        return UserDashboardPreferencesMapper.to_domain(model) if model else None

    async def find_by_user(
        self, user_id: int, user_type: UserType
    ) -> List[UserDashboardPreferences]:
        """Find all dashboard preferences for a user."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(self.model)
            .where(
                and_(
                    self.model.user_id == user_id,
                    self.model.user_type == user_type.value,
                )
            )
            .order_by(self.model.position.asc())
        )
        models = result.scalars().all()
        return [UserDashboardPreferencesMapper.to_domain(model) for model in models]

    async def update(self, preference: UserDashboardPreferences) -> UserDashboardPreferences:
        """Update an existing dashboard preference."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(self.model).where(self.model.id == preference.id)
        )
        model = result.scalar_one_or_none()
        if model:
            UserDashboardPreferencesMapper.update_model(model, preference)
            await session.flush()
            await session.refresh(model)
            return UserDashboardPreferencesMapper.to_domain(model)
        return preference

    async def upsert(self, preference: UserDashboardPreferences) -> UserDashboardPreferences:
        """Create or update a dashboard preference."""
        existing = await self.get_by_user_and_section(
            preference.user_id, preference.user_type, preference.section_id
        )
        if existing:
            # Update existing
            updated = existing.patch(
                position=preference.position,
                is_visible=preference.is_visible,
                width=preference.width,
                height=preference.height,
                configuration=preference.configuration,
            )
            return await self.update(updated)
        else:
            # Create new
            return await self.create(preference)

    async def delete(self, preference_id: int) -> bool:
        """Delete a dashboard preference."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(self.model).where(self.model.id == preference_id)
        )
        model = result.scalar_one_or_none()
        if model:
            await session.delete(model)
            await session.flush()
            return True
        return False

    async def delete_by_user_and_section(
        self, user_id: int, user_type: UserType, section_id: str
    ) -> bool:
        """Delete a dashboard preference by user and section."""
        session = self.unit_of_work.session
        result = await session.execute(
            delete(self.model).where(
                and_(
                    self.model.user_id == user_id,
                    self.model.user_type == user_type.value,
                    self.model.section_id == section_id,
                )
            )
        )
        await session.flush()
        return result.rowcount > 0

    async def bulk_upsert(
        self, preferences: List[UserDashboardPreferences]
    ) -> List[UserDashboardPreferences]:
        """Bulk create or update dashboard preferences."""
        session = self.unit_of_work.session
        results = []
        for preference in preferences:
            result = await self.upsert(preference)
            results.append(result)
        return results
