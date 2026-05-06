"""Dependency injection providers for Analytics endpoints."""

import logging
from typing import Any

from dependency_injector.wiring import inject, Provide
from fastapi import Depends

from app.bootstrap.application import ApplicationContainer
from app.application.analytics.use_cases.get_analytics import GetAnalyticsUseCase
from app.application.analytics.use_cases.get_kpis import GetKPIsUseCase
from app.application.analytics.use_cases.get_financial_summarization import GetFinancialSummarizationUseCase
from app.application.analytics.use_cases.get_provider_performance import GetProviderPerformanceUseCase
from app.application.analytics.use_cases.get_ar_ageing import GetARAgeingUseCase
from app.application.analytics.use_cases.get_denial_analytics import GetDenialAnalyticsUseCase
from app.application.analytics.use_cases.get_unbilled_claims_summary import GetUnbilledClaimsSummaryUseCase
from app.application.analytics.use_cases.get_appointment_list import GetAppointmentListUseCase
from app.application.analytics.use_cases.export_analytics import ExportAnalyticsUseCase

logger = logging.getLogger(__name__)


@inject
async def get_analytics_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> GetAnalyticsUseCase:
    """Get analytics use case with dependencies."""
    return GetAnalyticsUseCase(
        admin_user_repository=container.admin_user_repository(),
        org_user_repository=container.org_user_repository(),
        organization_repository=container.organization_repository(),
        unit_of_work=container.unit_of_work(),
        logger=container.logger(),
    )


@inject
async def get_kpis_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> GetKPIsUseCase:
    """Get KPIs use case with dependencies."""
    return GetKPIsUseCase(
        unit_of_work=container.unit_of_work(),
        logger_instance=container.logger(),
    )


@inject
async def get_financial_summarization_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> GetFinancialSummarizationUseCase:
    """Get financial summarization use case with dependencies."""
    return GetFinancialSummarizationUseCase(
        unit_of_work=container.unit_of_work(),
        logger_instance=container.logger(),
    )


@inject
async def get_provider_performance_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> GetProviderPerformanceUseCase:
    """Get provider performance use case with dependencies."""
    return GetProviderPerformanceUseCase(
        unit_of_work=container.unit_of_work(),
        logger_instance=container.logger(),
    )


@inject
async def get_ar_ageing_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> GetARAgeingUseCase:
    """Get AR ageing use case with dependencies."""
    return GetARAgeingUseCase(
        unit_of_work=container.unit_of_work(),
        logger_instance=container.logger(),
    )


@inject
async def get_denial_analytics_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> GetDenialAnalyticsUseCase:
    """Get denial analytics use case with dependencies."""
    return GetDenialAnalyticsUseCase(
        unit_of_work=container.unit_of_work(),
        logger_instance=container.logger(),
    )


@inject
async def get_unbilled_claims_summary_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> GetUnbilledClaimsSummaryUseCase:
    """Get unbilled claims summary use case with dependencies."""
    return GetUnbilledClaimsSummaryUseCase(
        unit_of_work=container.unit_of_work(),
        logger_instance=container.logger(),
    )


@inject
async def get_appointment_list_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> GetAppointmentListUseCase:
    """Get appointment list use case with dependencies."""
    return GetAppointmentListUseCase(
        unit_of_work=container.unit_of_work(),
        logger_instance=container.logger(),
    )


@inject
async def export_analytics_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
    get_kpis: GetKPIsUseCase = Depends(get_kpis_use_case),
    get_financial: GetFinancialSummarizationUseCase = Depends(get_financial_summarization_use_case),
    get_provider: GetProviderPerformanceUseCase = Depends(get_provider_performance_use_case),
    get_ar_ageing: GetARAgeingUseCase = Depends(get_ar_ageing_use_case),
    get_denial: GetDenialAnalyticsUseCase = Depends(get_denial_analytics_use_case),
    get_unbilled: GetUnbilledClaimsSummaryUseCase = Depends(get_unbilled_claims_summary_use_case),
) -> ExportAnalyticsUseCase:
    """Export analytics use case with dependencies."""
    return ExportAnalyticsUseCase(
        unit_of_work=container.unit_of_work(),
        get_kpis_use_case=get_kpis,
        get_financial_summarization_use_case=get_financial,
        get_provider_performance_use_case=get_provider,
        get_ar_ageing_use_case=get_ar_ageing,
        get_denial_analytics_use_case=get_denial,
        get_unbilled_claims_summary_use_case=get_unbilled,
        logger_instance=container.logger(),
    )

