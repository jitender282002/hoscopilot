"""Notifications Repository Implementation."""
from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from app.domain.notifications.entities import Notification
from app.domain.notifications.interfaces import NotificationsRepositoryInterface
from sqlalchemy import select, and_
from app.infrastructure.db.models.notifications.notification import NotificationModel
from app.infrastructure.db.repositories.base import BaseRepository


class NotificationsRepositoryImpl(BaseRepository, NotificationsRepositoryInterface):
    """Notifications repository implementation using SQLAlchemy."""

    model = NotificationModel

    async def create(self, notification: Notification) -> Notification:
        """Create a new notification."""
        session = self.unit_of_work.session
        model = NotificationModel(
            id=UUID(notification.id) if notification.id else None,
            user_id=str(notification.user_id),  # Convert int to string for model
            title=notification.title,
            message=notification.message,
            notification_type=notification.notification_type,
            is_read=notification.is_read,
            created_at=notification.created_at,
        )
        session.add(model)
        await session.flush()
        await session.refresh(model)
        return self._to_domain(model)

    async def get_by_id(self, notification_id: str) -> Optional[Notification]:
        """Get notification by ID."""
        session = self.unit_of_work.session
        stmt = select(self.model).where(self.model.id == UUID(notification_id))
        result = await session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def find_by_user_id(self, user_id: int) -> List[Notification]:
        """Find notifications by user ID."""
        session = self.unit_of_work.session
        stmt = (
            select(self.model)
            .where(self.model.user_id == str(user_id))  # Convert to string for model
            .order_by(self.model.created_at.desc())
        )
        result = await session.execute(stmt)
        rows = result.scalars().all()
        return [self._to_domain(row) for row in rows]

    async def find_unread(self, user_id: int) -> List[Notification]:
        """Find unread notifications for user."""
        session = self.unit_of_work.session
        stmt = (
            select(self.model)
            .where(
                and_(
                    self.model.user_id == str(user_id),  # Convert to string for model
                    self.model.is_read.is_(False)
                )
            )
            .order_by(self.model.created_at.desc())
        )
        result = await session.execute(stmt)
        rows = result.scalars().all()
        return [self._to_domain(row) for row in rows]

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[Notification]:
        """List all notifications with pagination."""
        session = self.unit_of_work.session
        stmt = (
            select(self.model)
            .offset(skip)
            .limit(limit)
            .order_by(self.model.created_at.desc())
        )
        result = await session.execute(stmt)
        rows = result.scalars().all()
        return [self._to_domain(row) for row in rows]

    async def update(self, notification: Notification) -> Notification:
        """Update an existing notification."""
        session = self.unit_of_work.session
        stmt = select(self.model).where(self.model.id == UUID(notification.id))
        result = await session.execute(stmt)
        model = result.scalar_one_or_none()
        if model:
            model.title = notification.title
            model.message = notification.message
            model.notification_type = notification.notification_type
            model.is_read = notification.is_read
            await session.flush()
            await session.refresh(model)
            return self._to_domain(model)
        return notification

    async def delete(self, notification_id: str) -> bool:
        """Delete a notification."""
        session = self.unit_of_work.session
        stmt = select(self.model).where(self.model.id == UUID(notification_id))
        result = await session.execute(stmt)
        model = result.scalar_one_or_none()
        if model:
            await session.delete(model)
            await session.flush()
            return True
        return False

    def _to_domain(self, model: NotificationModel) -> Notification:
        """Convert model to domain entity."""
        return Notification(
            id=str(model.id),  # UUID to string
            user_id=int(model.user_id),  # Convert string to int for domain
            title=model.title,
            message=model.message,
            notification_type=model.notification_type,
            is_read=model.is_read,
            created_at=model.created_at,
        )
