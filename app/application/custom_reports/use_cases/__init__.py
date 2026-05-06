"""Use cases for custom reports."""

from app.application.custom_reports.use_cases.get_available_tables import (
    GetAvailableColumnsUseCase,
    GetAvailableTablesUseCase,  # Backward compatibility alias
)
from app.application.custom_reports.use_cases.create_custom_report import CreateCustomReportUseCase
from app.application.custom_reports.use_cases.list_custom_reports import ListCustomReportsUseCase
from app.application.custom_reports.use_cases.update_custom_report import UpdateCustomReportUseCase
from app.application.custom_reports.use_cases.generate_report_data import GenerateReportDataUseCase
from app.application.custom_reports.use_cases.export_report_data import ExportReportDataUseCase
from app.application.custom_reports.use_cases.send_daily_report_emails import SendDailyReportEmailsUseCase

__all__ = [
    "GetAvailableColumnsUseCase",
    "GetAvailableTablesUseCase",  # Backward compatibility
    "CreateCustomReportUseCase",
    "ListCustomReportsUseCase",
    "UpdateCustomReportUseCase",
    "GenerateReportDataUseCase",
    "ExportReportDataUseCase",
    "SendDailyReportEmailsUseCase",
]
