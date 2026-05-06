"""Patient Medication History model for Aprima analytics."""

from __future__ import annotations

from typing import Optional
from datetime import datetime

from sqlalchemy import String, Text, DateTime, Index, BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class PatientMedicationHistoryAcuronCleanModel(Base):
    """Patient Medication History table model for Aprima analytics.
    
    This table contains patient medication history data.
    """

    __tablename__ = "aprima_patient_medication_history"
    __table_args__ = (
        {"extend_existing": True},
    )

    # Primary key - adjust based on actual table structure
    id: Mapped[Optional[int]] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

