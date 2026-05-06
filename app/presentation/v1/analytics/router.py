"""Analytics API Router."""

import io
from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from fastapi.responses import StreamingResponse
from loguru import logger
from datetime import date
from typing import Optional

from app.application.analytics.dto.response import (
    AnalyticsResponseDTO,
    KPIsResponseDTO,
    FinancialSummarizationResponseDTO,
    ProviderPerformanceResponseDTO,
    ARAgeingResponseDTO,
    DenialAnalyticsResponseDTO,
    UnbilledClaimSummaryResponseDTO,
    AppointmentListResponseDTO,
)
from app.application.analytics.dto.request import AnalyticsOrganizationFilterDTO
from app.application.analytics.use_cases.get_analytics import GetAnalyticsUseCase
from app.application.analytics.use_cases.get_kpis import GetKPIsUseCase
from app.application.analytics.use_cases.get_financial_summarization import GetFinancialSummarizationUseCase
from app.application.analytics.use_cases.get_provider_performance import GetProviderPerformanceUseCase
from app.application.analytics.use_cases.get_ar_ageing import GetARAgeingUseCase
from app.application.analytics.use_cases.get_denial_analytics import GetDenialAnalyticsUseCase
from app.application.analytics.use_cases.get_unbilled_claims_summary import GetUnbilledClaimsSummaryUseCase
from app.application.analytics.use_cases.get_appointment_list import GetAppointmentListUseCase
from app.application.analytics.use_cases.export_analytics import ExportAnalyticsUseCase, AnalyticsType
from app.core.auth import get_current_admin_entity
from app.core.middleware.rbac import RequireAuthenticated
from app.domain.admin_users.entities import AdminUser as AdminUserEntity
from .dependencies import (
    get_analytics_use_case,
    get_kpis_use_case,
    get_financial_summarization_use_case,
    get_provider_performance_use_case,
    get_ar_ageing_use_case,
    get_denial_analytics_use_case,
    get_unbilled_claims_summary_use_case,
    get_appointment_list_use_case,
    export_analytics_use_case,
)

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        500: {"description": "Internal server error"},
    },
)


@router.get(
    "/",
    response_model=AnalyticsResponseDTO,
    summary="Get Comprehensive Analytics",
    description="Get comprehensive analytics including user data, organization data, and general statistics.",
)
async def get_analytics(
    use_case: GetAnalyticsUseCase = Depends(get_analytics_use_case),
    current_admin: AdminUserEntity = Depends(get_current_admin_entity),
) -> AnalyticsResponseDTO:
    """
    Get comprehensive analytics across the system.

    Returns:
        - User analytics (admin users and org users)
        - Organization analytics
        - General statistics (audit logs, security logs, integrations, notifications)
    """
    try:
        logger.info(
            "Retrieving comprehensive analytics",
            extra={"admin_id": current_admin.id if current_admin else None},
        )

        result = await use_case.execute()

        logger.info(
            "Successfully retrieved comprehensive analytics",
            extra={"admin_id": current_admin.id if current_admin else None},
        )

        return result

    except Exception as e:
        logger.error(
            f"Error retrieving analytics: {str(e)}",
            extra={"admin_id": current_admin.id if current_admin else None},
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve analytics",
        )


@router.get(
    "/users",
    response_model=AnalyticsResponseDTO,
    summary="Get User Analytics",
    description="Get analytics specifically for user data (admin users and org users).",
)
async def get_user_analytics(
    use_case: GetAnalyticsUseCase = Depends(get_analytics_use_case),
    current_admin: AdminUserEntity = Depends(get_current_admin_entity),
) -> AnalyticsResponseDTO:
    """
    Get user analytics.

    Returns analytics for:
        - Admin users (counts, roles, activity)
        - Organization users (counts, roles, statuses, activity)
    """
    try:
        logger.info(
            "Retrieving user analytics",
            extra={"admin_id": current_admin.id if current_admin else None},
        )

        result = await use_case.execute()

        # Return full response (users, orgs, and stats for context)
        return result

    except Exception as e:
        logger.error(
            f"Error retrieving user analytics: {str(e)}",
            extra={"admin_id": current_admin.id if current_admin else None},
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user analytics",
        )


@router.get(
    "/organizations",
    response_model=AnalyticsResponseDTO,
    summary="Get Organization Analytics",
    description="Get analytics specifically for organization data.",
)
async def get_organization_analytics(
    use_case: GetAnalyticsUseCase = Depends(get_analytics_use_case),
    current_admin: AdminUserEntity = Depends(get_current_admin_entity),
) -> AnalyticsResponseDTO:
    """
    Get organization analytics.

    Returns analytics for:
        - Total organizations
        - Organizations by status
        - User distribution across organizations
        - Recent organization activity
    """
    try:
        logger.info(
            "Retrieving organization analytics",
            extra={"admin_id": current_admin.id if current_admin else None},
        )

        result = await use_case.execute()

        # Return full response but focus on organizations
        return result

    except Exception as e:
        logger.error(
            f"Error retrieving organization analytics: {str(e)}",
            extra={"admin_id": current_admin.id if current_admin else None},
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve organization analytics",
        )


@router.get(
    "/statistics",
    response_model=AnalyticsResponseDTO,
    summary="Get General Statistics",
    description="Get general system statistics (audit logs, security logs, integrations, notifications).",
)
async def get_statistics(
    use_case: GetAnalyticsUseCase = Depends(get_analytics_use_case),
    current_admin: AdminUserEntity = Depends(get_current_admin_entity),
) -> AnalyticsResponseDTO:
    """
    Get general system statistics.

    Returns statistics for:
        - Audit logs
        - Security logs
        - EHR integrations
        - Notifications
    """
    try:
        logger.info(
            "Retrieving general statistics",
            extra={"admin_id": current_admin.id if current_admin else None},
        )

        result = await use_case.execute()

        # Return full response but focus on statistics
        return result

    except Exception as e:
        logger.error(
            f"Error retrieving statistics: {str(e)}",
            extra={"admin_id": current_admin.id if current_admin else None},
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve statistics",
        )


# =============================================================================
# Aprima Analytics Endpoints
# =============================================================================


@router.get(
    "/kpis",
    response_model=KPIsResponseDTO,
    summary="Get Key Performance Indicators (KPIs)",
    description="Get KPIs including GCR, 90+ AR %, Insurance DAR, Ageing, Average Lag, and Denial rate from Aprima data.",
    dependencies=[Depends(RequireAuthenticated)],
)
async def get_kpis(
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    start_date: Optional[date] = Query(None, description="Start date (inclusive). If both start_date and end_date are omitted, returns accumulated data with no date filter."),
    end_date: Optional[date] = Query(None, description="End date (inclusive). If both omitted, returns accumulated data."),
    all_data: bool = Query(False, description="If true, include all data (no date filter). Same effect as omitting both start_date and end_date."),
    use_case: GetKPIsUseCase = Depends(get_kpis_use_case),
) -> KPIsResponseDTO:
    """Get Key Performance Indicators from Aprima data."""
    try:
        logger.info("Retrieving KPIs from Aprima data")
        
        filters = AnalyticsOrganizationFilterDTO(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
            all_data=all_data,
        )
        result = await use_case.execute(filters)
        
        logger.info("Successfully retrieved KPIs")
        return result
    except Exception as e:
        logger.error(f"Error retrieving KPIs: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve KPIs: {str(e)}",
        )


@router.get(
    "/financial-summarization",
    response_model=FinancialSummarizationResponseDTO,
    summary="Get Financial Summarization",
    description="Get financial summarization including charges, payments, adjustments over time and by payer from Aprima data.",
    dependencies=[Depends(RequireAuthenticated)],
)
async def get_financial_summarization(
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    start_date: Optional[date] = Query(None, description="Start date (inclusive)"),
    end_date: Optional[date] = Query(None, description="End date (inclusive)"),
    use_case: GetFinancialSummarizationUseCase = Depends(get_financial_summarization_use_case),
) -> FinancialSummarizationResponseDTO:
    """Get financial summarization from Aprima data."""
    try:
        logger.info("Retrieving financial summarization from Aprima data")
        
        filters = AnalyticsOrganizationFilterDTO(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
        )
        result = await use_case.execute(filters)
        
        logger.info("Successfully retrieved financial summarization")
        return result
    except Exception as e:
        logger.error(f"Error retrieving financial summarization: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve financial summarization: {str(e)}",
        )


@router.get(
    "/provider-performance",
    response_model=ProviderPerformanceResponseDTO,
    summary="Get Provider Performance",
    description="Get provider performance metrics including visits, revenue per visit, and GCR by provider from Aprima data.",
    dependencies=[Depends(RequireAuthenticated)],
)
async def get_provider_performance(
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    start_date: Optional[date] = Query(None, description="Start date (inclusive)"),
    end_date: Optional[date] = Query(None, description="End date (inclusive)"),
    use_case: GetProviderPerformanceUseCase = Depends(get_provider_performance_use_case),
) -> ProviderPerformanceResponseDTO:
    """Get provider performance from Aprima data."""
    try:
        logger.info("Retrieving provider performance from Aprima data")
        
        filters = AnalyticsOrganizationFilterDTO(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
        )
        result = await use_case.execute(filters)
        
        logger.info("Successfully retrieved provider performance")
        return result
    except Exception as e:
        logger.error(f"Error retrieving provider performance: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve provider performance: {str(e)}",
        )


@router.get(
    "/ar-ageing",
    response_model=ARAgeingResponseDTO,
    summary="Get AR Ageing",
    description="Get AR ageing day-wise. Filter by month+year, or by date range (start_date + end_date, or start_date + days for 'N days from start').",
    dependencies=[Depends(RequireAuthenticated)],
)
async def get_ar_ageing(
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    month: Optional[int] = Query(None, ge=1, le=12, description="Month (1-12); use with year"),
    year: Optional[int] = Query(None, ge=1900, le=2100, description="Year; use with month"),
    start_date: Optional[date] = Query(None, description="Start date for range; use with end_date or with days (e.g. 30 days from start)"),
    end_date: Optional[date] = Query(None, description="End date for range; use with start_date"),
    days: Optional[int] = Query(None, ge=1, le=366, description="Number of days from start_date (e.g. 30 for 30 days starting from start_date)"),
    use_case: GetARAgeingUseCase = Depends(get_ar_ageing_use_case),
) -> ARAgeingResponseDTO:
    """Get AR ageing from Aprima data (day-wise). Filter by month+year or by date range (start_date + end_date, or start_date + days)."""
    try:
        logger.info("Retrieving AR ageing from Aprima data")
        filters = AnalyticsOrganizationFilterDTO(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
            month=month,
            year=year,
            days=days,
        )
        result = await use_case.execute(filters)
        
        logger.info("Successfully retrieved AR ageing")
        return result
    except Exception as e:
        logger.error(f"Error retrieving AR ageing: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve AR ageing: {str(e)}",
        )


@router.get(
    "/denial-analytics",
    response_model=DenialAnalyticsResponseDTO,
    summary="Get Denial Analytics",
    description="Get denial analytics including denial trends and reasons from Aprima data.",
    dependencies=[Depends(RequireAuthenticated)],
)
async def get_denial_analytics(
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    start_date: Optional[date] = Query(None, description="Start date (inclusive)"),
    end_date: Optional[date] = Query(None, description="End date (inclusive)"),
    use_case: GetDenialAnalyticsUseCase = Depends(get_denial_analytics_use_case),
) -> DenialAnalyticsResponseDTO:
    """Get denial analytics from Aprima data."""
    try:
        logger.info("Retrieving denial analytics from Aprima data")
        
        filters = AnalyticsOrganizationFilterDTO(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
        )
        result = await use_case.execute(filters)
        
        logger.info("Successfully retrieved denial analytics")
        return result
    except Exception as e:
        error_msg = str(e).replace("{", "{{").replace("}", "}}")  # Escape braces for logging
        logger.error(f"Error retrieving denial analytics: {error_msg}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve denial analytics: {str(e)}",
        )


@router.get(
    "/unbilled-claims-summary",
    response_model=UnbilledClaimSummaryResponseDTO,
    summary="Get Unbilled Claims Summary",
    description="Get unbilled claims summary including provider vs charts open, ready to bill, and average lag from Aprima data.",
    dependencies=[Depends(RequireAuthenticated)],
)
async def get_unbilled_claims_summary(
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    start_date: Optional[date] = Query(None, description="Start date (inclusive)"),
    end_date: Optional[date] = Query(None, description="End date (inclusive)"),
    use_case: GetUnbilledClaimsSummaryUseCase = Depends(get_unbilled_claims_summary_use_case),
) -> UnbilledClaimSummaryResponseDTO:
    """Get unbilled claims summary from Aprima data."""
    try:
        logger.info("Retrieving unbilled claims summary from Aprima data")
        
        filters = AnalyticsOrganizationFilterDTO(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
        )
        result = await use_case.execute(filters)
        
        logger.info("Successfully retrieved unbilled claims summary")
        return result
    except Exception as e:
        logger.error(f"Error retrieving unbilled claims summary: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve unbilled claims summary: {str(e)}",
        )


@router.get(
    "/appointments",
    response_model=AppointmentListResponseDTO,
    summary="Get Appointment List",
    description="Get appointment list with status and type names resolved from aprima_list_appointment_status and aprima_list_appointment_type.",
    dependencies=[Depends(RequireAuthenticated)],
)
async def get_appointment_list(
    start_date: Optional[date] = Query(None, description="Start date filter (inclusive)"),
    end_date: Optional[date] = Query(None, description="End date filter (inclusive)"),
    limit: int = Query(200, ge=1, le=500, description="Max appointments to return"),
    use_case: GetAppointmentListUseCase = Depends(get_appointment_list_use_case),
) -> AppointmentListResponseDTO:
    """Get appointments with resolved status_name and type_name from previously unused aprima tables."""
    try:
        result = await use_case.execute(start_date=start_date, end_date=end_date, limit=limit)
        return result
    except Exception as e:
        logger.error(f"Error retrieving appointment list: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve appointment list: {str(e)}",
        )


@router.get(
    "/export",
    summary="Export Analytics to Excel",
    description="""Export analytics data to Excel file based on analytics type.

**Supported types:**
- `kpis` - Key Performance Indicators
- `financial-summarization` - Financial summarization data
- `provider-performance` - Provider performance metrics
- `ar-ageing` - AR ageing analysis
- `denial-analytics` - Denial analytics
- `unbilled-claims-summary` - Unbilled claims summary
- `all` - Export all analytics types in one Excel file with multiple sheets

**Note:** When `analytics_type` is `all`, all analytics types will be exported as separate sheets in a single Excel file.
    """,
    dependencies=[Depends(RequireAuthenticated)],
)
async def export_analytics(
    analytics_type: AnalyticsType = Query(
        AnalyticsType.ALL,
        description="Type of analytics to export. Use 'all' to export all types in one file."
    ),
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    start_date: Optional[date] = Query(None, description="Start date (inclusive)"),
    end_date: Optional[date] = Query(None, description="End date (inclusive)"),
    use_case: ExportAnalyticsUseCase = Depends(export_analytics_use_case),
) -> StreamingResponse:
    """Export analytics data to Excel file."""
    try:
        if analytics_type == AnalyticsType.ALL:
            logger.info("Exporting all analytics types to Excel")
        else:
            logger.info(f"Exporting {analytics_type.value} analytics to Excel")
        
        filters = AnalyticsOrganizationFilterDTO(
            organization_id=organization_id,
            start_date=start_date,
            end_date=end_date,
        )
        
        excel_bytes, filename = await use_case.execute(analytics_type, filters)
        
        if analytics_type == AnalyticsType.ALL:
            logger.info("Successfully exported all analytics types to Excel")
        else:
            logger.info(f"Successfully exported {analytics_type.value} analytics to Excel")
        
        # Determine content type based on file extension
        content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        if filename.endswith(".csv"):
            content_type = "text/csv"
        
        return StreamingResponse(
            io.BytesIO(excel_bytes),
            media_type=content_type,
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
            },
        )
    except Exception as e:
        logger.error(f"Error exporting analytics: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export analytics: {str(e)}",
        )

