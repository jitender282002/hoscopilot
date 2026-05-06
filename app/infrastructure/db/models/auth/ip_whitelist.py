"""IP Whitelist SQLAlchemy Model."""
from __future__ import annotations

from sqlalchemy import Column, String, Integer, ForeignKey, Text, Boolean, Index
from sqlalchemy.orm import relationship

from app.infrastructure.db.mixins import BigIntPKMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class IPWhitelistModel(Base, BigIntPKMixin, TimestampMixin):
    """IP Whitelist database model."""

    __tablename__ = "ip_whitelist"
    __table_args__ = (
        Index("idx_ip_whitelist_ip_address", "ip_address"),
        Index("idx_ip_whitelist_user_id", "user_id"),
        {
            "comment": "Stores whitelisted IP addresses for users and organizations"
        }
    )

    ip_address = Column(String(45), nullable=False, comment="IPv4 or IPv6 address")
    description = Column(Text, nullable=True, comment="Optional description for the IP")
    is_active = Column(Boolean, default=True, nullable=False)
    user_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True)
    user_type = Column(String(20), nullable=False, default="admin")  # 'admin' or 'org_user'
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)

    # Relationships
    user = relationship("AdminUserModel", back_populates="ip_whitelist_entries")
    organization = relationship("OrganizationModel", back_populates="ip_whitelist_entries")

    def __repr__(self) -> str:
        return f"<IPWhitelist {self.ip_address} for {self.user_type} {self.user_id or self.organization_id}>"
