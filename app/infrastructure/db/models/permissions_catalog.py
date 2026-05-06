from __future__ import annotations

from typing import Optional

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class PermissionsCatalog(Base):
    """Global catalog of permission keys and their human-readable descriptions."""

    __tablename__ = "permissions_catalog"



    permission_key: Mapped[str] = mapped_column(String(128), primary_key=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
