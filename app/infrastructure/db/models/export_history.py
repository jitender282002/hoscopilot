"""Export History SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, Text, Index

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class ExportHistoryModel(Base, UUIDMixin, TimestampMixin):
    """Export History database model."""

    __tablename__ = "export_history"

    user_id = Column(String(36), nullable=False, index=True)
    export_type = Column(String(20), nullable=False)
    resource_type = Column(String(50), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=True)
    status = Column(String(20), nullable=False, default="pending")
    error_message = Column(Text, nullable=True)

    __table_args__ = (
        Index("idx_export_history_user_id", user_id),
        Index("idx_export_history_status", status),
    )
