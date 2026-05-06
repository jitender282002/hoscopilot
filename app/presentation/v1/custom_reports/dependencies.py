"""Dependency injection providers for Custom Reports endpoints."""

import logging
from typing import Any

from dependency_injector.wiring import inject, Provide
from fastapi import Depends

from app.bootstrap.application import ApplicationContainer
from app.application.custom_reports.use_cases import (
    GetAvailableColumnsUseCase,
    CreateCustomReportUseCase,
    ListCustomReportsUseCase,
    UpdateCustomReportUseCase,
    GenerateReportDataUseCase,
    ExportReportDataUseCase,
    SendDailyReportEmailsUseCase,
)
from app.infrastructure.custom_reports.repository_impl import CustomReportRepositoryImpl

logger = logging.getLogger(__name__)


@inject
async def get_custom_report_repository(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> CustomReportRepositoryImpl:
    """Get CustomReportRepository with dependencies."""
    return CustomReportRepositoryImpl(
        unit_of_work=container.unit_of_work(),
    )


@inject
async def get_create_custom_report_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> CreateCustomReportUseCase:
    """Get CreateCustomReport use case with dependencies."""
    unit_of_work = container.unit_of_work()
    repository = CustomReportRepositoryImpl(unit_of_work)
    return CreateCustomReportUseCase(
        repository=repository,
        unit_of_work=unit_of_work,
        logger_instance=logger,
    )


@inject
async def get_list_custom_reports_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> ListCustomReportsUseCase:
    """Get ListCustomReports use case with dependencies."""
    unit_of_work = container.unit_of_work()
    repository = CustomReportRepositoryImpl(unit_of_work)
    return ListCustomReportsUseCase(
        repository=repository,
        unit_of_work=unit_of_work,
        logger_instance=logger,
    )


@inject
async def get_update_custom_report_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> UpdateCustomReportUseCase:
    """Get UpdateCustomReport use case with dependencies."""
    unit_of_work = container.unit_of_work()
    repository = CustomReportRepositoryImpl(unit_of_work)
    return UpdateCustomReportUseCase(
        repository=repository,
        unit_of_work=unit_of_work,
        logger_instance=logger,
    )


@inject
async def get_generate_report_data_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> GenerateReportDataUseCase:
    """Get GenerateReportData use case with dependencies."""
    unit_of_work = container.unit_of_work()
    repository = CustomReportRepositoryImpl(unit_of_work)
    return GenerateReportDataUseCase(
        repository=repository,
        unit_of_work=unit_of_work,
        logger_instance=logger,
    )


@inject
async def get_export_report_data_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> ExportReportDataUseCase:
    """Get ExportReportData use case with dependencies (includes email_service for send report by email)."""
    unit_of_work = container.unit_of_work()
    repository = CustomReportRepositoryImpl(unit_of_work)
    email_service = container.email_service()
    return ExportReportDataUseCase(
        repository=repository,
        unit_of_work=unit_of_work,
        email_service=email_service,
        logger_instance=logger,
    )


@inject
async def get_send_daily_report_emails_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> SendDailyReportEmailsUseCase:
    """Get SendDailyReportEmails use case (for cron/scheduler: send reports with send_email_daily=True)."""
    unit_of_work = container.unit_of_work()
    report_repo = CustomReportRepositoryImpl(unit_of_work)
    email_service = container.email_service()
    export_uc = ExportReportDataUseCase(
        repository=report_repo,
        unit_of_work=unit_of_work,
        email_service=email_service,
        logger_instance=logger,
    )
    admin_repo = container.admin_user_repository()
    return SendDailyReportEmailsUseCase(
        report_repository=report_repo,
        export_use_case=export_uc,
        admin_user_repository=admin_repo,
        unit_of_work=unit_of_work,
        logger_instance=logger,
    )
