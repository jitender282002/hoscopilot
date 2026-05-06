from __future__ import annotations

from datetime import datetime
from typing import Optional, Dict, Any, TYPE_CHECKING

from sqlalchemy import BigInteger, String, Boolean, DateTime, ForeignKey, Index
from sqlalchemy import JSON as SA_JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.infrastructure.db.mixins import BigIntPKMixin
from app.infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from app.infrastructure.db.models import OrganizationModel, EHRIntegrationModel


class EHRRawData(Base, BigIntPKMixin):
    """Raw EHR payloads ingested from an external integration."""

    __tablename__ = "ehr_raw_data"
    __table_args__ = (
        Index("ix_ehr_raw_org_type", "organization_id", "resource_type"),
        Index("ix_ehr_raw_integration", "integration_id"),
        Index("ix_ehr_raw_external_id", "external_id"),
        Index("ix_ehr_raw_processed", "processed"),
        Index("ix_ehr_raw_received_at", "received_at"),
        Index("ix_ehr_raw_payload_hash", "payload_hash"),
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
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    external_id: Mapped[Optional[str]] = mapped_column(
        String(512), nullable=True, index=True
    )
    payload: Mapped[Dict[str, Any]] = mapped_column(SA_JSON, nullable=False)
    payload_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    processed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    organization: Mapped["OrganizationModel"] = relationship(
        "OrganizationModel", back_populates="raw_data", lazy="joined"
    )
    integration: Mapped[Optional["EHRIntegrationModel"]] = relationship(
        "EHRIntegrationModel", back_populates="raw_data", lazy="joined"
    )
