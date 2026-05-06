from __future__ import annotations

from typing import Optional

from sqlalchemy import String, BigInteger, Boolean, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.mixins import TimestampMixin, BigIntPKMixin
from app.infrastructure.db.models.base import Base


class UserNotificationPreferencesModel(Base, BigIntPKMixin, TimestampMixin):
    """Store user-specific notification preferences."""

    __tablename__ = "user_notification_preferences"

    __table_args__ = (
        UniqueConstraint(
            "user_id", "user_type",
            name="uq_user_notification_preferences",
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

    # Application Settings - Notification Preferences
    send_to_dashboard: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        doc="Send all notifications to dashboard (Application Settings)"
    )

    # Future scope - Email notifications
    send_to_email: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
        default=None,
        doc="Send all notifications via email (Future scope)"
    )

    # Future scope - Denial Trend Notification
    denial_trend_enabled: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
        default=None,
        doc="Enable denial trend notifications (Future scope)"
    )

    # Future scope - Cash Flow Notification
    cash_flow_enabled: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
        default=None,
        doc="Enable cash flow notifications (Future scope)"
    )

    def __repr__(self) -> str:
        return (
            f"<UserNotificationPreferencesModel "
            f"id={self.id} user_id={self.user_id} user_type={self.user_type} "
            f"send_to_dashboard={self.send_to_dashboard}>"
        )
