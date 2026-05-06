"""Aprima list appointment status – for resolving appointmentstatusuid to status name in appointment reports."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class AprimaListAppointmentStatusModel(Base):
    """Maps to table aprima_list_appointment_status. Join to aprima_appointment on appointmentstatusuid for status name."""

    __tablename__ = "aprima_list_appointment_status"
    __table_args__ = (
        Index("ix_aprima_list_appointment_status_uid", "appointmentstatusuid"),
        {"extend_existing": True},
    )

    appointmentstatusuid: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
