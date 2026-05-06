"""EHR Integration SQLAlchemy Model."""
from __future__ import annotations

from datetime import datetime
from typing import Optional, Dict, Any, List, TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Index,
    DefaultClause,
    JSON,
    Boolean,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import EHRIntegrationStatusEnum
from app.infrastructure.db.enums import ehr_integration_status_enum
from app.infrastructure.db.mixins import BigIntPKMixin, TimestampMixin, SoftDeleteMixin
from app.infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from app.infrastructure.db.models import OrganizationModel, EHRSyncJob, EHRRawData


class EHRIntegrationModel(Base, BigIntPKMixin, TimestampMixin, SoftDeleteMixin):
    """Configuration for an external EHR integration per organization."""

    __tablename__ = "ehr_integrations"
    __table_args__ = (
        Index("ix_ehr_integrations_org_provider", "organization_id", "provider_name"),
    )

    __soft_delete_targets__ = {"admin": "AdminUserModel", "org_user": "OrgUserModel"}

    organization_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider_name: Mapped[str] = mapped_column(String(128), nullable=False)
    config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    auth_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    client_id: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    client_secret_enc: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True, index=False
    )
    token_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    base_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    scopes: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    rate_limit_per_min: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, index=True
    )
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[Optional[EHRIntegrationStatusEnum]] = mapped_column(
        ehr_integration_status_enum,
        nullable=True,
        default=EHRIntegrationStatusEnum.PENDING,
        server_default=DefaultClause(f"{EHRIntegrationStatusEnum.PENDING.value}"),
    )
    is_active: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=False, default=True)

    organization: Mapped["OrganizationModel"] = relationship(
        "OrganizationModel", back_populates="ehr_integrations", lazy="joined"
    )
    sync_jobs: Mapped[List["EHRSyncJob"]] = relationship(
        "EHRSyncJob",
        back_populates="integration",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    raw_data: Mapped[List["EHRRawData"]] = relationship(
        "EHRRawData",
        back_populates="integration",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
