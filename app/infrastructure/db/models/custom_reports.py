"""Custom Reports database model."""

from __future__ import annotations

from typing import Dict, Any, Optional, List

from sqlalchemy import String, BigInteger, JSON as SA_JSON, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.mixins import BigIntPKMixin, TimestampMixin
from app.infrastructure.db.models.base import Base


class CustomReportModel(Base, BigIntPKMixin, TimestampMixin):
    """Database model for storing custom report configurations."""

    __tablename__ = "custom_reports"

    report_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        doc="Name of the custom report"
    )

    organization_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
        doc="Organization ID that owns this report"
    )

    created_by: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
        doc="User ID who created this report"
    )

    output_filters: Mapped[List[str]] = mapped_column(
        SA_JSON,
        nullable=False,
        doc="List of Aprima table names selected as output filters (multi-select)"
    )

    x_axis: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="Aprima table name used for X-axis"
    )

    y_axis: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="Aprima table name used for Y-axis"
    )

    configuration: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        SA_JSON,
        nullable=True,
        doc="Additional configuration for the report (filters, formulas, etc.)"
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Whether the report is active"
    )

    send_email_daily: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="When true, this report is sent by email every day (at scheduled time, e.g. 11:00 AM CST) to the report creator",
    )

    def __repr__(self) -> str:
        return (
            f"<CustomReportModel "
            f"id={self.id} report_name={self.report_name} "
            f"x_axis={self.x_axis} y_axis={self.y_axis}>"
        )
