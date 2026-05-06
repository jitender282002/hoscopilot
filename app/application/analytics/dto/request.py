"""Request DTOs for analytics endpoints."""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class AnalyticsOrganizationFilterDTO(BaseModel):
    """Filter DTO for analytics queries by organization."""

    organization_id: Optional[int] = Field(None, description="Filter by organization ID")
    start_date: Optional[date] = Field(None, description="Start date (inclusive)")
    end_date: Optional[date] = Field(None, description="End date (inclusive)")
    all_data: bool = Field(False, description="If true, include all data (no date filter)")
    # AR Ageing: filter by month+year, or by date range (start_date + end_date, or start_date + days)
    month: Optional[int] = Field(None, ge=1, le=12, description="Month (1-12) for AR Ageing; use with year")
    year: Optional[int] = Field(None, ge=1900, le=2100, description="Year for AR Ageing; use with month")
    days: Optional[int] = Field(
        None, ge=1, le=366,
        description="Number of days from start_date (e.g. 30 for '30 days starting from start_date'); use with start_date",
    )

    model_config = {"from_attributes": True}

