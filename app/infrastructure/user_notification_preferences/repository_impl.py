from __future__ import annotations

from abc import ABC
from typing import Optional

from sqlalchemy import select, and_

from app.domain.user_notification_preferences.entities import UserNotificationPreferences
from app.domain.user_notification_preferences.interfaces import UserNotificationPreferencesRepositoryInterface
from app.domain.enums.user_type import UserType
from app.infrastructure.db.models.user_notification_preferences import UserNotificationPreferencesModel
from app.infrastructure.user_notification_preferences.mapper import UserNotificationPreferencesMapper
from app.infrastructure.db.unit_of_work import UnitOfWork


class UserNotificationPreferencesRepositoryImpl(
    UserNotificationPreferencesRepositoryInterface, ABC
):
    """User Notification Preferences repository implementation using SQLAlchemy with Unit of Work."""

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work
        self.model = UserNotificationPreferencesModel

    async def get_by_user(
        self, user_id: int, user_type: UserType
    ) -> Optional[UserNotificationPreferences]:
        """Get notification preferences for a user."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(self.model).where(
                and_(
                    self.model.user_id == user_id,
                    self.model.user_type == user_type.value,
                )
            )
        )
        model = result.scalar_one_or_none()
        return UserNotificationPreferencesMapper.to_domain(model) if model else None

    async def upsert(
        self, preference: UserNotificationPreferences
    ) -> UserNotificationPreferences:
        """Create or update notification preferences."""
        existing = await self.get_by_user(preference.user_id, preference.user_type)
        
        if existing:
            # Update existing
            updated = existing.patch(
                send_to_dashboard=preference.send_to_dashboard,
                send_to_email=preference.send_to_email,
                denial_trend_enabled=preference.denial_trend_enabled,
                cash_flow_enabled=preference.cash_flow_enabled,
            )
            return await self._update(updated)
        else:
            # Create new
            return await self._create(preference)
    
    async def _create(
        self, preference: UserNotificationPreferences
    ) -> UserNotificationPreferences:
        """Create a new notification preference."""
        session = self.unit_of_work.session
        model = UserNotificationPreferencesMapper.to_model(preference)
        session.add(model)
        await session.flush()
        await session.refresh(model)
        return UserNotificationPreferencesMapper.to_domain(model)
    
    async def _update(
        self, preference: UserNotificationPreferences
    ) -> UserNotificationPreferences:
        """Update an existing notification preference."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(self.model).where(
                and_(
                    self.model.user_id == preference.user_id,
                    self.model.user_type == preference.user_type.value,
                )
            )
        )
        model = result.scalar_one_or_none()
        if model:
            UserNotificationPreferencesMapper.update_model(model, preference)
            await session.flush()
            await session.refresh(model)
            return UserNotificationPreferencesMapper.to_domain(model)
        return preference
