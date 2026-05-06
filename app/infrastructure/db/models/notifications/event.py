"""Notification Event SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, Text, JSON, Boolean, Index

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class NotificationEventModel(Base, UUIDMixin, TimestampMixin):
    """Notification Event database model."""

    __tablename__ = "notification_events"

    recipient_id = Column(String(36), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, nullable=False, default=False)
    data = Column(JSON, nullable=True)

    __table_args__ = (
        Index("idx_notification_events_recipient_id", recipient_id),
        Index("idx_notification_events_is_read", is_read),
    )
