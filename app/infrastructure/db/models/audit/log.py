"""Audit Log SQLAlchemy Model."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, String, Text, JSON, Index, ForeignKey, BigInteger
from sqlalchemy.orm import relationship, Mapped

from app.infrastructure.db.mixins import UUIDMixin, TimestampMixin
from app.infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from app.infrastructure.db.models.admin_user import AdminUserModel


class AuditLogModel(Base, UUIDMixin, TimestampMixin):
    """Audit Log database model."""

    __tablename__ = "audit_logs"

    # Actor References
    actor_admin_id = Column(
        BigInteger,
        ForeignKey("admin_users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    actor_org_user_id = Column(
        BigInteger,
        ForeignKey("org_users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    organization_id = Column(
        BigInteger,
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Action & Target
    action = Column(String(50), nullable=False, index=True)
    target_type = Column(String(50), nullable=True)  # e.g., "user", "document"
    target_id = Column(String(50), nullable=True)

    # Metadata
    severity = Column(String(20), nullable=True)  # e.g., "info", "warning"
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    request_id = Column(String(50), nullable=True)

    # Data Changes
    old_data = Column(JSON, nullable=True)
    new_data = Column(JSON, nullable=True)

    # Relationships
    actor_admin: Mapped[Optional["AdminUserModel"]] = relationship(
        "AdminUserModel",
        back_populates="audit_logs",
        foreign_keys=[actor_admin_id],
    )

    __table_args__ = (
        Index("idx_audit_logs_actor_org_user", actor_org_user_id),
        Index("idx_audit_logs_action", action),
        Index("idx_audit_logs_target", target_type, target_id),
        Index("idx_audit_logs_organization", organization_id),
        Index("idx_audit_logs_request_id", request_id),
    )
