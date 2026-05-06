"""Audit Security Event SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, Text, JSON, Index

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class AuditSecurityEventModel(Base, UUIDMixin, TimestampMixin):
    """Audit Security Event database model."""

    __tablename__ = "audit_security_events"

    event_type = Column(String(50), nullable=False, index=True)
    severity = Column(String(20), nullable=False, index=True)
    description = Column(Text, nullable=False)
    affected_user_id = Column(String(36), nullable=True, index=True)
    triggered_by_user_id = Column(String(36), nullable=True)
    resource = Column(String(255), nullable=True)
    details = Column(JSON, nullable=True)

    __table_args__ = (
        Index("idx_audit_security_event_type", event_type),
        Index("idx_audit_security_severity", severity),
        Index("idx_audit_security_affected_user", affected_user_id),
    )
