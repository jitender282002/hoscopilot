from __future__ import annotations

from typing import Optional, Dict, Any

from sqlalchemy import String, BigInteger, Integer, Boolean, JSON as SA_JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.mixins import TimestampMixin, BigIntPKMixin
from app.infrastructure.db.models.base import Base


class UserDashboardPreferencesModel(Base, BigIntPKMixin, TimestampMixin):
    """Store user-specific dashboard layout preferences and section configurations."""

    __tablename__ = "user_dashboard_preferences"

    __table_args__ = (
        UniqueConstraint(
            "user_id", "user_type", "section_id",
            name="uq_user_dashboard_section",
        ),
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        index=True,
        doc="ID of the user (can be admin_user.id or org_user.id)"
    )

    user_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        doc="Type of user: 'admin' or 'org_user'"
    )

    section_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        doc="Identifier for the dashboard section (e.g., 'kpis', 'financial-summarization', 'provider-performance', etc.)"
    )

    position: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        doc="Display order/position of the section (lower numbers appear first)"
    )

    is_visible: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        doc="Whether the section is visible on the dashboard"
    )

    width: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Width of the section in grid units (optional, for responsive layouts)"
    )

    height: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        doc="Height of the section in grid units (optional, for responsive layouts)"
    )

    configuration: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        SA_JSON,
        nullable=True,
        doc="Additional configuration for the section (e.g., chart settings, filters, etc.)"
    )

    def __repr__(self) -> str:
        return (
            f"<UserDashboardPreferencesModel "
            f"id={self.id} user_id={self.user_id} user_type={self.user_type} "
            f"section_id={self.section_id} position={self.position} "
            f"is_visible={self.is_visible}>"
        )
