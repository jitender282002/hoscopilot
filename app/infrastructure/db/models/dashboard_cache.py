from __future__ import annotations

from datetime import datetime
from typing import Optional, Dict, Any, TYPE_CHECKING

from sqlalchemy import BigInteger, String, DateTime, ForeignKey, Index
from sqlalchemy import JSON as SA_JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.infrastructure.db.mixins import BigIntPKMixin
from app.infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from app.infrastructure.db.models import OrganizationModel


class DashboardCacheModel(Base, BigIntPKMixin):
    """Cached dashboard data per organization and widget key."""

    __tablename__ = "dashboard_cache"
    __table_args__ = (
        Index(
            "ix_dashboard_cache_org_widget",
            "organization_id",
            "widget_key",
            unique=True,
        ),
        Index("ix_dashboard_cache_refreshed", "refreshed_at"),
    )



    organization_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    widget_key: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    data: Mapped[Optional[Dict[str, Any]]] = mapped_column(SA_JSON, nullable=True)
    refreshed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    organization: Mapped["OrganizationModel"] = relationship(
        "OrganizationModel", back_populates="dashboard_cache", lazy="joined"
    )
