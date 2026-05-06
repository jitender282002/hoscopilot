"""Charge Analysis model for Aprima analytics."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import String, Numeric, DateTime, BigInteger, Index, Text, Double
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class ChargeAnalysisAcuronModel(Base):
    """Charge Analysis table model for Aprima analytics.
    
    This is the main table with financial data: charges, payments, adjustments, balances.
    Maps to actual table: aprima_charge_analysis
    """

    __tablename__ = "aprima_charge_analysis"
    __table_args__ = (
        Index("ix_charge_analysis_service_date", "service_date_start"),
        Index("ix_charge_analysis_provider", "provider"),
        Index("ix_charge_analysis_posting_date", "posting_date"),
        {"extend_existing": True},
    )

    # Use composite primary key: superbill_id + procedure_code + display_order
    # This should uniquely identify each charge line item
    superbill_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, primary_key=True)
    procedure_code: Mapped[Optional[str]] = mapped_column(Text, nullable=True, primary_key=True)
    display_order: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, primary_key=True)
    
    provider: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    payer_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    plan_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    patient_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    patient_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    patient_program: Mapped[Optional[float]] = mapped_column(Double, nullable=True)
    
    service_date_start: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, index=True)
    superbill_status_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    service_site: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    modifier: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    diagnosis_code: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    diagnosis_pointer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    procedure_group: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    account_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Financial fields - these are the key fields for analytics
    procedure_charge: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)  # Charges
    posting_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, index=True)
    
    insurance_payment: Mapped[Optional[float]] = mapped_column(Double, nullable=True)  # Payments
    patient_payment: Mapped[Optional[float]] = mapped_column(Double, nullable=True)
    
    insurance_adjustment: Mapped[Optional[float]] = mapped_column(Double, nullable=True)  # Adjustments
    patient_adjustment: Mapped[Optional[float]] = mapped_column(Double, nullable=True)
    
    insurance_balance: Mapped[Optional[float]] = mapped_column(Double, nullable=True)  # AR Balances
    patient_balance: Mapped[Optional[float]] = mapped_column(Double, nullable=True)
    total_balance: Mapped[Optional[float]] = mapped_column(Double, nullable=True)
    
    is_batch_closed: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
