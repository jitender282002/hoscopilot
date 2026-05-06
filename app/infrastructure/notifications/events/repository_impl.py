"""Notification Events Repository Implementation.

This module provides a concrete implementation of the NotificationEventsRepositoryInterface
using SQLAlchemy as the ORM. It follows Clean Architecture principles by keeping
database concerns separate from domain logic.
"""
from __future__ import annotations

import logging
from typing import List, Optional, TypeVar, Type
from uuid import UUID

from sqlalchemy import select, and_, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.notifications.events import NotificationEvent
from app.domain.notifications.events.interfaces import NotificationEventsRepositoryInterface
from app.infrastructure.db.models.notifications.event import NotificationEventModel
from app.infrastructure.db.repositories.base import BaseRepository

logger = logging.getLogger(__name__)
T = TypeVar('T')


class NotificationEventsRepositoryImpl(NotificationEventsRepositoryInterface, BaseRepository):
    """Notification Events repository implementation using SQLAlchemy.

    This class implements the NotificationEventsRepositoryInterface using SQLAlchemy
    as the ORM. It handles all database operations for notification events.
    """



    async def create(self, event: NotificationEvent) -> NotificationEvent:
        """Create a new notification event."""
        db_event = self.model(
            id=event.id,
            recipient_id=event.recipient_id,
            event_type=event.event_type,
            message=event.message,
            is_read=event.is_read,
            data=event.data or {}
        )
        self.session.add(db_event)
        await self.session.flush()
        await self.session.refresh(db_event)
        return self._to_domain(db_event)

    async def get_by_id(self, event_id: str) -> Optional[NotificationEvent]:
        """Get notification event by ID."""
        stmt = select(self.model).where(self.model.id == UUID(event_id))
        result = await self.session.execute(stmt)
        if db_event := result.scalar_one_or_none():
            return self._to_domain(db_event)
        return None

    async def find_by_recipient_id(self, recipient_id: str) -> List[NotificationEvent]:
        """Find notification events by recipient ID."""
        stmt = (
            select(self.model)
            .where(self.model.recipient_id == UUID(recipient_id))
            .order_by(self.model.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return [self._to_domain(row) for row in result.scalars()]

    async def find_unread_events(self, recipient_id: str) -> List[NotificationEvent]:
        """Find unread notification events for recipient."""
        stmt = (
            select(self.model)
            .where(
                and_(
                    self.model.recipient_id == UUID(recipient_id),
                    self.model.is_read.is_(False)
                )
            )
            .order_by(self.model.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return [self._to_domain(row) for row in result.scalars()]

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[NotificationEvent]:
        """List all notification events with pagination."""
        stmt = (
            select(self.model)
            .order_by(self.model.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [self._to_domain(row) for row in result.scalars()]

    async def update(self, event: NotificationEvent) -> NotificationEvent:
        """Update an existing notification event."""
        stmt = (
            select(self.model)
            .where(self.model.id == event.id)
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        db_event = result.scalar_one_or_none()

        if not db_event:
            raise ValueError(f"Notification event with ID {event.id} not found")

        # Update fields
        for field in ['event_type', 'message', 'is_read', 'data']:
            if hasattr(event, field):
                setattr(db_event, field, getattr(event, field))

        await self.session.flush()
        await self.session.refresh(db_event)
        return self._to_domain(db_event)

    async def delete(self, event_id: str) -> bool:
        """Delete a notification event."""
        stmt = (
            delete(self.model)
            .where(self.model.id == UUID(event_id))
            .returning(self.model.id)
        )
        result = await self.session.execute(stmt)
        return bool(result.scalar_one_or_none())

    async def mark_as_read(self, notification_id: UUID) -> bool:
        """Mark a notification as read."""
        stmt = (
            update(self.model)
            .where(self.model.id == notification_id)
            .values(is_read=True)
            .returning(self.model.id)
        )
        result = await self.session.execute(stmt)
        return bool(result.scalar_one_or_none())

    def _to_domain(self, model: NotificationEventModel) -> NotificationEvent:
        """Convert a database model to a domain entity.

        Args:
            model: The database model to convert

        Returns:
            Domain entity representation of the model

        Raises:
            ValueError: If the model is None
        """
        if model is None:
            raise ValueError("Cannot convert None to domain entity")

        return NotificationEvent(
            id=model.id,
            recipient_id=model.recipient_id,
            event_type=model.event_type,
            message=model.message,
            is_read=model.is_read,
            data=model.data or {},
            created_at=model.created_at,
            updated_at=model.updated_at
        )

    async def bulk_mark_as_read(self, notification_ids: List[UUID]) -> int:
        """Mark multiple notifications as read in a single operation."""
        if not notification_ids:
            return 0

        stmt = (
            update(self.model)
            .where(self.model.id.in_(notification_ids))
            .values(is_read=True)
        )
        result = await self.session.execute(stmt)
        return result.rowcount or 0
