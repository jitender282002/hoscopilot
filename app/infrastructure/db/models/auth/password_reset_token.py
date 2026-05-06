from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import String, DateTime, Index, BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.mixins import BigIntPKMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class PasswordResetToken(Base, BigIntPKMixin, TimestampMixin):
    """Password reset tokens for admin and org users."""

    __tablename__ = "password_reset_tokens"
    __table_args__ = (
        Index("ix_password_reset_tokens_user_email", "user_id", "email"),
        Index("ix_password_reset_tokens_token_hash", "token_hash"),
    )



    user_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # 'admin' or 'org_user'
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    used_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_used: Mapped[bool] = mapped_column(default=False, nullable=False)
