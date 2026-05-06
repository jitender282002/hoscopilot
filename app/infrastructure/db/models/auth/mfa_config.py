"""MFA Configuration SQLAlchemy Model."""
from __future__ import annotations

from enum import Enum

from sqlalchemy import Column, String, DateTime, Boolean, Enum as SQLEnum, ForeignKey, Integer
from sqlalchemy.orm import relationship

from app.infrastructure.db.mixins import BigIntPKMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class MFAMethodEnum(str, Enum):
    TOTP = "totp"
    SMS = "sms"
    EMAIL = "email"


class MFAConfigModel(Base, BigIntPKMixin, TimestampMixin):
    """MFA Configuration database model."""

    __tablename__ = "mfa_configs"
    __table_args__ = {
        "comment": "Stores MFA configuration for users"
    }

    user_id = Column(Integer, ForeignKey("admin_users.id"), nullable=False, index=True)
    user_type = Column(String(20), nullable=False, default="admin")  # 'admin' or 'org_user'
    method = Column(SQLEnum(MFAMethodEnum), nullable=False)
    is_enabled = Column(Boolean, default=False, nullable=False)
    secret = Column(String(255), nullable=True)  # For TOTP secret
    phone_number = Column(String(20), nullable=True)  # For SMS
    email = Column(String(320), nullable=True)  # For email
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    last_verified_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("AdminUserModel", back_populates="mfa_configs")

    def __repr__(self) -> str:
        return f"<MFAConfig {self.method} for user {self.user_id}>"
