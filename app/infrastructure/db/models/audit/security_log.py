"""Security Log SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, Text, JSON, Index

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class SecurityLogModel(Base, UUIDMixin, TimestampMixin):
    """Security Log database model."""

    __tablename__ = "security_logs"

    user_id = Column(String(36), nullable=False, index=True)
    event_type = Column(String(50), nullable=False, index=True)
    description = Column(Text, nullable=False)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    resource = Column(String(255), nullable=True)
    action = Column(String(50), nullable=True)
    status = Column(String(20), nullable=False, default="success")
    severity = Column(String(20), nullable=False, default="info")
    event_metadata = Column(JSON, nullable=True)

    __table_args__ = (
        Index("idx_security_logs_user_id", user_id),
        Index("idx_security_logs_event_type", event_type),
    )
