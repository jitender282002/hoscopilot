"""Request DTOs for custom reports."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class CreateCustomReportDTO(BaseModel):
    """DTO for creating a custom report.
    
    Custom reports use the aprima_charge_analysis table.
    - output_filters: List of column names to include in the report output
    - x_axis: Column name for X-axis (for chart visualization)
    - y_axis: Column name for Y-axis (for chart visualization)
    
    The data is returned as-is from the table without any formulas or aggregation.
    """

    report_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Name of the custom report"
    )
    output_filters: List[str] = Field(
        ...,
        min_length=1,
        description="List of column names to include in the report output (from aprima_charge_analysis)"
    )
    x_axis: str = Field(
        ...,
        description="Column name for X-axis in chart visualization (e.g., 'provider', 'payer_name', 'service_date_start')"
    )
    y_axis: str = Field(
        ...,
        description="Column name for Y-axis in chart visualization (e.g., 'procedure_charge', 'total_balance')"
    )
    organization_id: Optional[int] = Field(
        None,
        description="Organization ID (optional, defaults to user's organization)"
    )
    configuration: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional configuration options"
    )


class GenerateReportDataDTO(BaseModel):
    """DTO for generating raw report data.
    
    Generates raw data from aprima_charge_analysis table based on the saved report configuration.
    Returns data as-is without any formulas or aggregation.
    """

    report_id: int = Field(
        ...,
        description="ID of the saved custom report"
    )
    start_date: Optional[str] = Field(
        None,
        description="Start date for data filtering (ISO format: YYYY-MM-DD)"
    )
    end_date: Optional[str] = Field(
        None,
        description="End date for data filtering (ISO format: YYYY-MM-DD)"
    )
    additional_filters: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional filters to apply (e.g., {'provider': 'Dr. Smith', 'payer_name': 'Medicare'})"
    )
    limit: Optional[int] = Field(
        1000,
        ge=1,
        le=10000,
        description="Maximum number of records to return (default: 1000, max: 10000)"
    )
    send_email: bool = Field(
        False,
        description="When true, send the exported report by email to the logged-in user. Ignored if not authenticated.",
    )
    email_to: Optional[List[str]] = Field(
        None,
        description="Optional: when send_email is true, report is sent to the logged-in user; this field is set automatically.",
    )


class UpdateCustomReportDTO(BaseModel):
    """DTO for updating a custom report."""

    report_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=255,
        description="Updated name of the custom report"
    )
    output_filters: Optional[List[str]] = Field(
        None,
        min_length=1,
        description="Updated list of column names to include"
    )
    x_axis: Optional[str] = Field(
        None,
        description="Updated X-axis column name"
    )
    y_axis: Optional[str] = Field(
        None,
        description="Updated Y-axis column name"
    )
    configuration: Optional[Dict[str, Any]] = Field(
        None,
        description="Updated configuration options"
    )
    is_active: Optional[bool] = Field(
        None,
        description="Whether the report is active"
    )
    send_email_daily: Optional[bool] = Field(
        None,
        description="When true, this report is sent by email every day (at scheduled time, e.g. 11:00 AM CST) to the report creator",
    )


class AdHocGenerateReportDataDTO(BaseModel):
    """DTO for generating report data without a saved report.
    
    Useful for previewing or exporting data while configuring a report.
    """

    report_name: str = Field(
        "Ad-Hoc Report",
        description="Name for the report (used in export filename)"
    )
    output_filters: List[str] = Field(
        ...,
        min_length=1,
        description="List of column names to include in the report output"
    )
    start_date: Optional[str] = Field(
        None,
        description="Start date for data filtering (ISO format: YYYY-MM-DD)"
    )
    end_date: Optional[str] = Field(
        None,
        description="End date for data filtering (ISO format: YYYY-MM-DD)"
    )
    additional_filters: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional filters to apply"
    )
    limit: Optional[int] = Field(
        1000,
        ge=1,
        le=10000,
        description="Maximum number of records to return (default: 1000, max: 10000)"
    )
    send_email: bool = Field(
        False,
        description="When true, send the exported report by email to the addresses in email_to",
    )
    email_to: Optional[List[str]] = Field(
        None,
        description="Email addresses to send the report to when send_email is true",
    )
