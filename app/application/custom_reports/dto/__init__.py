"""DTOs for custom reports."""

from app.application.custom_reports.dto.request import (
    CreateCustomReportDTO,
    GenerateReportDataDTO,
    UpdateCustomReportDTO,
    AdHocGenerateReportDataDTO,
)
from app.application.custom_reports.dto.response import (
    ReportDataPointDTO,
    CustomReportResponseDTO,
    ReportDataResponseDTO,
    CustomReportListResponseDTO,
    ColumnInfoDTO,
    AvailableColumnsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreateCustomReportDTO",
    "GenerateReportDataDTO",
    "UpdateCustomReportDTO",
    "AdHocGenerateReportDataDTO",
    # Response DTOs
    "ReportDataPointDTO",
    "CustomReportResponseDTO",
    "ReportDataResponseDTO",
    "CustomReportListResponseDTO",
    "ColumnInfoDTO",
    "AvailableColumnsResponseDTO",
]
