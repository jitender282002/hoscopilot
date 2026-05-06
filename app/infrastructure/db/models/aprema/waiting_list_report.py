"""Waiting List Report model for Aprima analytics."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Index, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class WaitingListReportAcuronCleanModel(Base):
    """Waiting list table model for Aprima analytics.
    
    Maps to actual table: aprima_waiting_list_details. Column names match DB.
    Unbilled API uses provideruid, startdatetime via raw SQL.
    """

    __tablename__ = "aprima_waiting_list_details"
    __table_args__ = (
        Index("ix_waiting_list_provideruid", "provideruid"),
        Index("ix_waiting_list_start", "startdatetime"),
        {"extend_existing": True},
    )

    waitinglistdetailuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True, primary_key=True)
    provideruid: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    startdatetime: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    enddatetime: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    patientuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    appointmentuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    servicesiteuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lastmodifieddate: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

