"""Custom Reports application layer."""

from app.application.custom_reports.dto import (
    CreateCustomReportDTO,
    GenerateReportDataDTO,
    UpdateCustomReportDTO,
    ReportDataPointDTO,
    CustomReportResponseDTO,
    ReportDataResponseDTO,
    CustomReportListResponseDTO,
    ColumnInfoDTO,
    AvailableColumnsResponseDTO,
)
from app.application.custom_reports.use_cases import (
    GetAvailableColumnsUseCase,
    GetAvailableTablesUseCase,  # Backward compatibility
    CreateCustomReportUseCase,
    ListCustomReportsUseCase,
    GenerateReportDataUseCase,
)

__all__ = [
    # Request DTOs
    "CreateCustomReportDTO",
    "GenerateReportDataDTO",
    "UpdateCustomReportDTO",
    # Response DTOs
    "ReportDataPointDTO",
    "CustomReportResponseDTO",
    "ReportDataResponseDTO",
    "CustomReportListResponseDTO",
    "ColumnInfoDTO",
    "AvailableColumnsResponseDTO",
    # Use Cases
    "GetAvailableColumnsUseCase",
    "GetAvailableTablesUseCase",
    "CreateCustomReportUseCase",
    "ListCustomReportsUseCase",
    "GenerateReportDataUseCase",
]
