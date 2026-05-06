"""Aprima visit diagnosis – visit-level diagnosis (visituid, code, name) for analytics."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class AprimaVisitDiagnosisModel(Base):
    """Maps to table aprima_visit_diagnosis. Join to visit for diagnosis names per visit."""

    __tablename__ = "aprima_visit_diagnosis"
    __table_args__ = (
        Index("ix_aprima_visit_diagnosis_visit", "visituid"),
        {"extend_existing": True},
    )

    visitdiagnosisuid: Mapped[Optional[str]] = mapped_column(Text, primary_key=True)
    visituid: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    code: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    code10: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
