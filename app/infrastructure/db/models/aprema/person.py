"""Aprima person table – for resolving personuid/patientuid to display name (e.g. waiting list, reports)."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class AprimaPersonModel(Base):
    """Maps to table aprima_person. Use to show patient/person names instead of UIDs when table exists."""

    __tablename__ = "aprima_person"
    __table_args__ = (
        Index("ix_aprima_person_uid", "personuid"),
        {"extend_existing": True},
    )

    personuid: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    fullname: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    firstname: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lastname: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
