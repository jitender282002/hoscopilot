from __future__ import annotations

from datetime import datetime
from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import String, Boolean, ForeignKey, DefaultClause
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import AdminRoleEnum
from app.infrastructure.db.enums import admin_role_enum
from app.infrastructure.db.mixins import BigIntPKMixin, SoftDeleteMixin, TimestampMixin
from app.infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from .audit_log import AuditLogModel
    from .org_users.user import OrgUserModel


class AdminUserModel(Base, BigIntPKMixin, SoftDeleteMixin, TimestampMixin):
    """SQLAlchemy model for admin users.

    Attributes:
        id: Unique identifier (primary key)
        name: Full name of the admin user
        email: Email address (unique, indexed)
        username: Username (unique, indexed)
        password: (String type)
        is_active: Whether the user account is active
        role: Admin role (SUPERADMIN, ADMIN, MANAGER, etc.)
        created_by: ID of the admin who created this user
        last_login_at: Timestamp of the last login
        created_at: Creation timestamp (inherited from TimestampMixin)
        updated_at: Last update timestamp (inherited from TimestampMixin)
        deleted_at: Soft delete timestamp (inherited from SoftDeleteMixin)
    """

    __tablename__ = "admin_users"

    name: Mapped[str | None] = mapped_column(
        String(128), nullable=True, doc="Full name of the admin user"
    )

    email: Mapped[str] = mapped_column(
        String(320),
        unique=True,
        index=True,
        nullable=False,
        doc="Email address (must be unique)",
    )

    username: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        index=True,
        nullable=False,
        doc="Username (must be unique)",
    )

    password: Mapped[str] = mapped_column(String, nullable=False, doc="password")

    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, doc="Whether the user account is active"
    )

    role: Mapped[AdminRoleEnum] = mapped_column(
        admin_role_enum,
        nullable=False,
        default=AdminRoleEnum.ADMIN,
        server_default=DefaultClause(f"{AdminRoleEnum.ADMIN.value}"),
        doc="Admin role (SUPERADMIN, ADMIN, MANAGER, etc.)",
    )

    created_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("admin_users.id", use_alter=True, ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="ID of the admin who created this user",
    )

    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        default=None, nullable=True, doc="Timestamp of the user's last login"
    )

    # Relationships
    audit_logs: Mapped[List["AuditLogModel"]] = relationship(
        "AuditLogModel",
        back_populates="actor_admin",
        foreign_keys="AuditLogModel.actor_admin_id",
        doc="Audit logs created by this admin",
    )

    created_by_admin: Mapped[Optional["AdminUserModel"]] = relationship(
        "AdminUserModel",
        remote_side="AdminUserModel.id",
        foreign_keys=[created_by],
        doc="Admin who created this user",
    )

    created_org_users: Mapped[List["OrgUserModel"]] = relationship(
        "OrgUserModel",
        back_populates="created_by_admin",
        foreign_keys="OrgUserModel.created_by",
        doc="Net users created by this admin",
    )

    def __str__(self) -> str:
        return f"{self.username} ({self.email})"
