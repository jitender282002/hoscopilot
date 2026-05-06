"""Aprima list appointment type – for resolving appointmenttypeuid to type name."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class AprimaListAppointmentTypeModel(Base):
    """Maps to table aprima_list_appointment_type. Join to aprima_appointment on appointmenttypeuid for type name."""

    __tablename__ = "aprima_list_appointment_type"
    __table_args__ = (
        Index("ix_aprima_list_appointment_type_uid", "appointmenttypeuid"),
        {"extend_existing": True},
    )

    appointmenttypeuid: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
