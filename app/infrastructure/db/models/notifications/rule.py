"""Notification Rule SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, JSON, Boolean, Index

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin, SoftDeleteMixin
from app.infrastructure.db.models.base import Base


class NotificationRuleModel(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """Notification Rule database model."""

    __tablename__ = "notification_rules"

    __soft_delete_targets__ = {"admin": "AdminUserModel", "org_user": "OrgUserModel"}

    organization_id = Column(String(36), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    trigger_condition = Column(JSON, nullable=False)
    notification_type = Column(String(50), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        Index("idx_notification_rules_org_id", organization_id),
        Index("idx_notification_rules_is_active", is_active),
    )
