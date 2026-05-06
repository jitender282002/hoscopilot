from __future__ import annotations

from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import String, Index, DefaultClause, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import OrganizationStatusEnum
from app.infrastructure.db.enums import organization_status_enum
from app.infrastructure.db.mixins import BigIntPKMixin, SoftDeleteMixin, TimestampMixin
from app.infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from app.infrastructure.db.models import (
        AdminUserModel,
        OrgUserModel,
        DashboardCacheModel,
        EHRIntegrationModel,
        EHRRawData,
        EHRSyncJob,
    )
    from app.infrastructure.db.models.org_users.invitation import Invitation


class OrganizationModel(Base, BigIntPKMixin, SoftDeleteMixin, TimestampMixin):
    """Organization domain model."""

    __tablename__ = "organizations"
    __table_args__ = (Index("ix_organizations_name", "name"),)

    __mapper_args__ = {"confirm_deleted_rows": False}

    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    external_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    status: Mapped[OrganizationStatusEnum] = mapped_column(
        organization_status_enum,
        nullable=False,
        default=OrganizationStatusEnum.ACTIVE,
        server_default=DefaultClause(f"'{OrganizationStatusEnum.ACTIVE.value}'"),
    )

    created_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("admin_users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Relationships
    admin: Mapped[Optional["AdminUserModel"]] = relationship(
        "AdminUserModel",
        foreign_keys=[created_by],
        doc="Admin user who created this organization",
    )

    org_users: Mapped[List["OrgUserModel"]] = relationship(
        "OrgUserModel",
        back_populates="organization",
        cascade="all, delete-orphan",
    )

    ehr_integrations: Mapped[List["EHRIntegrationModel"]] = relationship(
        "EHRIntegrationModel",
        back_populates="organization",
        cascade="all, delete-orphan",
    )

    dashboard_cache: Mapped[List["DashboardCacheModel"]] = relationship(
        "DashboardCacheModel",
        back_populates="organization",
        cascade="all, delete-orphan",
    )

    raw_data: Mapped[List["EHRRawData"]] = relationship(
        "EHRRawData",
        back_populates="organization",
        cascade="all, delete-orphan",
    )

    sync_jobs: Mapped[List["EHRSyncJob"]] = relationship(
        "EHRSyncJob",
        back_populates="organization",
        cascade="all, delete-orphan",
    )

    invitations: Mapped[List["Invitation"]] = relationship(
        "Invitation",
        cascade="all, delete-orphan",
    )
