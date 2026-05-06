"""Response DTOs for custom reports."""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ReportDataPointDTO(BaseModel):
    """DTO for a single data point in the report (for chart view)."""

    x_value: Any = Field(..., description="Value for X-axis (grouping value)")
    y_value: Any = Field(..., description="Value for Y-axis (aggregated value)")
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional data for this data point"
    )


class RawDataRowDTO(BaseModel):
    """DTO for a single raw data row."""
    
    data: Dict[str, Any] = Field(
        ...,
        description="Raw column values as key-value pairs"
    )


class CustomReportResponseDTO(BaseModel):
    """DTO for custom report response."""

    id: int = Field(..., description="Report ID")
    report_name: str = Field(..., description="Name of the report")
    output_filters: List[str] = Field(..., description="Selected output filter columns")
    x_axis: str = Field(..., description="X-axis column name")
    y_axis: str = Field(..., description="Y-axis column name")
    organization_id: Optional[int] = Field(None, description="Organization ID")
    created_by: Optional[int] = Field(None, description="User ID who created the report")
    configuration: Optional[Dict[str, Any]] = Field(None, description="Additional configuration")
    is_active: bool = Field(True, description="Whether the report is active")
    send_email_daily: bool = Field(
        False,
        description="When true, this report is sent by email every day at the scheduled time to the report creator",
    )
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")


class ReportDataResponseDTO(BaseModel):
    """DTO for generated report data - returns raw column data."""

    report_id: int = Field(..., description="Report ID")
    report_name: str = Field(..., description="Report name")
    columns: List[str] = Field(
        ...,
        description="List of column names in the data"
    )
    column_labels: Dict[str, str] = Field(
        ...,
        description="Display labels for each column"
    )
    rows: List[Dict[str, Any]] = Field(
        ...,
        description="Raw data rows with column values"
    )
    total_records: int = Field(..., description="Total number of records returned")
    total_available: int = Field(..., description="Total records available (before limit)")
    filters_applied: Optional[Dict[str, Any]] = Field(
        None,
        description="Filters that were applied to generate this data"
    )
    generated_at: datetime = Field(..., description="Data generation timestamp")


class CustomReportListResponseDTO(BaseModel):
    """DTO for listing custom reports."""

    reports: List[CustomReportResponseDTO] = Field(..., description="List of custom reports")
    total: int = Field(..., description="Total number of reports")


class ColumnInfoDTO(BaseModel):
    """DTO for column information."""

    column_name: str = Field(..., description="Database column name")
    display_name: str = Field(..., description="Human-readable display name")
    description: Optional[str] = Field(None, description="Description of the column")
    data_type: str = Field(..., description="Data type (string, numeric, date, integer)")
    category: str = Field(..., description="Column category (financial, date, provider, etc.)")


class AvailableColumnsResponseDTO(BaseModel):
    """DTO for available columns response."""

    table_name: str = Field(
        default="aprima_charge_analysis",
        description="Source table name"
    )
    columns: List[ColumnInfoDTO] = Field(
        ...,
        description="List of available columns for selection"
    )
    x_axis_columns: List[str] = Field(
        ...,
        description="Columns recommended for X-axis (categorical/date columns)"
    )
    y_axis_columns: List[str] = Field(
        ...,
        description="Columns recommended for Y-axis (numeric columns)"
    )
    categories: Dict[str, str] = Field(
        ...,
        description="Column categories with display names"
    )
