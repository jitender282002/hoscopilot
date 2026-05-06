from __future__ import annotations

from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import (
    String,
    Text,
    DateTime,
    ForeignKey,
    Index,
    BigInteger,
    DefaultClause,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import EHRSyncStatusEnum
from app.infrastructure.db.enums import ehr_sync_status_enum
from app.infrastructure.db.mixins import BigIntPKMixin, TimestampMixin
from app.infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from app.infrastructure.db.models import OrganizationModel, EHRIntegrationModel


class EHRSyncJob(Base, BigIntPKMixin, TimestampMixin):
    """Represents a scheduled or running EHR sync job for an organization."""

    __tablename__ = "ehr_sync_jobs"
    __table_args__ = (
        Index("ix_ehr_sync_jobs_org_status", "organization_id", "status"),
        Index("ix_ehr_sync_jobs_integration", "integration_id"),
        Index("ix_ehr_sync_jobs_run_at", "run_at"),
    )



    organization_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    integration_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        ForeignKey("ehr_integrations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    job_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[EHRSyncStatusEnum] = mapped_column(
        ehr_sync_status_enum,
        nullable=False,
        index=True,
        default=EHRSyncStatusEnum.IDLE,
        server_default=DefaultClause(f"{EHRSyncStatusEnum.IDLE.value}"),
    )
    cursor: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_success_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_error_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_error_msg: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    run_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    organization: Mapped["OrganizationModel"] = relationship(
        "OrganizationModel", lazy="joined", back_populates="sync_jobs"
    )
    integration: Mapped[Optional["EHRIntegrationModel"]] = relationship(
        "EHRIntegrationModel", back_populates="sync_jobs", lazy="joined"
    )
