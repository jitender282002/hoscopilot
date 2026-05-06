"""Permission SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, Text, Index

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class PermissionModel(Base, UUIDMixin, TimestampMixin):
    """Permission database model."""

    __tablename__ = "permissions"

    resource = Column(String(100), nullable=False, index=True)
    action = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)

    __table_args__ = (
        Index("idx_permissions_resource", resource),
        Index("idx_permissions_action", action),
        Index("idx_permissions_resource_action", resource, action),
    )
