"""Provider List Clean model for Aprima analytics."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import String, Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class ProviderListAcuronCleanModel(Base):
    """Provider List Clean table model for Aprima analytics.
    
    This table contains cleaned provider information data.
    """

    __tablename__ = "aprima_provider_list_clean"
    __table_args__ = (
        Index("ix_provider_list_clean_npi", "npi"),
        Index("ix_provider_list_clean_provider_type", "provider_type"),
        {"extend_existing": True},
    )

    # Use provider_name as primary key (adjust if needed)
    provider_name: Mapped[str] = mapped_column(Text, primary_key=True)
    
    specialty: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    address1: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone1: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone2: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    npi: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    provider_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    fte: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    prm_license: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

