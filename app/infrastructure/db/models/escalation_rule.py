"""Escalation Rule SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, Text, JSON, Boolean, Integer, Index

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin, SoftDeleteMixin
from app.infrastructure.db.models.base import Base


class EscalationRuleModel(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """Escalation Rule database model."""

    __tablename__ = "escalation_rules"

    __soft_delete_targets__ = {"admin": "AdminUserModel", "org_user": "OrgUserModel"}

    organization_id = Column(String(36), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    trigger_condition = Column(JSON, nullable=False)
    action = Column(String(255), nullable=False)
    priority = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        Index("idx_escalation_rules_org_id", organization_id),
        Index("idx_escalation_rules_is_active", is_active),
    )
