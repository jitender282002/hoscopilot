"""Integration Job Run SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, DateTime, Text, JSON, Index

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class IntegrationJobRunModel(Base, UUIDMixin, TimestampMixin):
    """Integration Job Run database model."""

    __tablename__ = "integration_job_runs"

    job_id = Column(String(36), nullable=False, index=True)
    status = Column(String(20), nullable=False, index=True)
    started_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)

    __table_args__ = (
        Index("idx_integration_job_runs_job_id", job_id),
        Index("idx_integration_job_runs_status", status),
    )
