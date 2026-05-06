from __future__ import annotations

from typing import Optional, Dict, Any

from sqlalchemy import JSON as SA_JSON
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.mixins import TimestampMixin
from app.infrastructure.db.models.base import Base


class SystemSettingModel(Base, TimestampMixin):
    """Simple key-value configuration store for system-wide settings."""

    __tablename__ = "system_settings"



    key: Mapped[str] = mapped_column(String(255), primary_key=True)
    value: Mapped[Optional[Dict[str, Any]]] = mapped_column(SA_JSON, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
