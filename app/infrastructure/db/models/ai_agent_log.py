"""AI Agent Log SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, Text, JSON, Float, Index

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class AIAgentLogModel(Base, UUIDMixin, TimestampMixin):
    """AI Agent Log database model."""

    __tablename__ = "ai_agent_logs"

    agent_id = Column(String(36), nullable=False, index=True)
    agent_name = Column(String(255), nullable=False)
    status = Column(String(20), nullable=False, index=True)
    action_type = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    duration_seconds = Column(Float, nullable=True)

    __table_args__ = (
        Index("idx_ai_agent_logs_agent_id", agent_id),
        Index("idx_ai_agent_logs_status", status),
    )
