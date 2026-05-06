"""Visit Excel model for Aprima analytics."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, BigInteger, Index, Text, Double
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class VisitExcellAcuronModel(Base):
    """Visit table model for Aprima analytics.
    
    Maps to the actual table: aprima_visit (dashboard: KPIs Total Visits, Provider Performance).
    Column names match the database schema (UIDs). Use visitdate for date filters (cast to date if stored as text).
    """

    __tablename__ = "aprima_visit"
    __table_args__ = (
        Index("idx_visit_excel_visitdate", "visitdate"),
        Index("idx_visit_excel_renderingprovideruid", "renderingprovideruid"),
        {"extend_existing": True},
    )

    # DB columns (actual schema): visituid, visitdate (text), patientuid, provideruid, etc.
    visituid: Mapped[Optional[str]] = mapped_column(Text, nullable=True, primary_key=True)
    visitdate: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)  # text in DB; cast to date in queries
    patientuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    provideruid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    renderingprovideruid: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    servicesiteuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    financialcenteruid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    clinicalnotetypeuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lastmodifieddate: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
