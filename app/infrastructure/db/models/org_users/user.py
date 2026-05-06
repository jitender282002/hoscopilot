from __future__ import annotations

from datetime import datetime
from typing import List, TYPE_CHECKING, Optional

from sqlalchemy import String, ForeignKey, BigInteger, Boolean, DateTime
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql.schema import UniqueConstraint, DefaultClause

from app.domain.enums import OrgUserRoleEnum, OrgUserPermissionEnum, OrgUserStatusEnum
from app.infrastructure.db.enums import (
    org_user_role_enum,
    org_user_permission_enum,
    org_user_status_enum,
)
from app.infrastructure.db.mixins import SoftDeleteMixin, TimestampMixin, BigIntPKMixin
from app.infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from app.infrastructure.db.models import (
        OrganizationModel,
        AdminUserModel,
    )


class OrgUserModel(Base, BigIntPKMixin, SoftDeleteMixin, TimestampMixin):
    __tablename__ = "org_users"

    __soft_delete_targets__ = {"admin": "AdminUserModel", "org_user": "OrgUserModel"}

    __mapper_args__ = {"confirm_deleted_rows": False}

    __table_args__ = (
        UniqueConstraint("organization_id", "email", name="uq_org_user_email_per_org"),
        UniqueConstraint(
            "organization_id", "username", name="uq_org_user_username_per_org"
        ),
    )

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    username: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    password: Mapped[str] = mapped_column(String, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    role: Mapped[OrgUserRoleEnum] = mapped_column(
        org_user_role_enum,
        default=OrgUserRoleEnum.USER,
        server_default=DefaultClause(f"'{OrgUserRoleEnum.USER.value}'"),
    )

    permissions: Mapped[List[OrgUserPermissionEnum]] = mapped_column(
        ARRAY(org_user_permission_enum),
        nullable=True,
        default=list,
    )

    status: Mapped[OrgUserStatusEnum] = mapped_column(
        org_user_status_enum,
        default=OrgUserStatusEnum.INVITED,
        server_default=DefaultClause(f"'{OrgUserStatusEnum.INVITED.value}'"),
    )

    organization_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(
            "organizations.id",
            use_alter=True,
            ondelete="CASCADE",
            name="fk_orguser_org",
        ),
        nullable=False,
        index=True,
    )

    created_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("admin_users.id", use_alter=True, ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="ID of the admin who created this user",
    )

    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        doc="Timestamp of the last login",
    )

    password_changed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        doc="Timestamp when password was last changed. Used for 30-day expiration check.",
    )

    profile_photo_url: Mapped[Optional[str]] = mapped_column(
        String(512),
        nullable=True,
        doc="URL to the user's profile photo stored in S3",
    )

    organization: Mapped["OrganizationModel"] = relationship(
        "OrganizationModel",
        back_populates="org_users",
        foreign_keys=[organization_id],
    )

    created_by_admin: Mapped[Optional["AdminUserModel"]] = relationship(
        "AdminUserModel",
        back_populates="created_org_users",
        foreign_keys=[created_by],
        doc="Admin who created this user",
    )
