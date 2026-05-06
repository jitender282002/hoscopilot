"""Acuron Report Lists model for Aprima analytics.

This is a metadata table that lists available reports, not the actual data table.
The main data table for analytics is aprima_charge_analysis.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Text, Double
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class AcuronReportModel(Base):
    """Acuron Report Lists table model for Aprima analytics.
    
    This is a metadata table that lists available reports.
    The actual financial data is in aprima_charge_analysis.
    """

    __tablename__ = "aprima_report_lists"
    __table_args__ = (
        {"extend_existing": True},
    )

    # Use composite primary key since table doesn't have explicit id
    # Using tablename + report_name as composite key (assuming they're unique together)
    category: Mapped[Optional[str]] = mapped_column(Text, nullable=True, primary_key=True)
    report_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True, primary_key=True)
    subcategory: Mapped[Optional[float]] = mapped_column(Double, nullable=True)
    tablename: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
