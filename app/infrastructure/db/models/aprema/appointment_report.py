"""Appointment Report model for Aprima analytics."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import BigInteger, Index, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class AppointmentReportAcuronModel(Base):
    """Appointment table model for Aprima analytics.
    
    Maps to actual table: aprima_appointment. Column names match DB (UIDs; use for date/status filters).
    Legacy names (payer_name, appointment_status, start_date_time) were from appointment_report_accuron.
    """

    __tablename__ = "aprima_appointment"
    __table_args__ = (
        Index("ix_aprima_appointment_provider", "provideruid"),
        Index("ix_aprima_appointment_start", "startdatetime"),
        {"extend_existing": True},
    )

    appointmentuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True, primary_key=True)
    startdatetime: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    enddatetime: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    appointmentstatusuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    appointmenttypeuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    patientuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    provideruid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    servicesiteuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    accountuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    calendaruid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    checkindatetime: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dischargedatetime: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lastmodifieddate: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
