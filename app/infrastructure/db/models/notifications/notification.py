"""Notification SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, Text, Boolean, Index

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class NotificationModel(Base, UUIDMixin, TimestampMixin):
    """Notification database model."""

    __tablename__ = "notifications"

    user_id = Column(String(36), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), nullable=False)
    is_read = Column(Boolean, nullable=False, default=False)

    __table_args__ = (
        Index("idx_notifications_user_id", user_id),
        Index("idx_notifications_is_read", is_read),
    )
