"""Custom Reports API router.

Custom reports use the aprima_charge_analysis table.
Users can:
- Select columns to include in output (output_filters)
- Select one column for X-axis (grouping/categorical)
- Select one column for Y-axis (numeric aggregation)
- Generate report data with optional date filters
- Export report data to CSV or Excel
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from loguru import logger
from typing import Optional
import io

from app.application.custom_reports.dto import (
    CreateCustomReportDTO,
    UpdateCustomReportDTO,
    GenerateReportDataDTO,
    AdHocGenerateReportDataDTO,
    CustomReportResponseDTO,
    ReportDataResponseDTO,
    CustomReportListResponseDTO,
    AvailableColumnsResponseDTO,
)
from app.application.custom_reports.use_cases import (
    GetAvailableColumnsUseCase,
    CreateCustomReportUseCase,
    ListCustomReportsUseCase,
    UpdateCustomReportUseCase,
    GenerateReportDataUseCase,
    ExportReportDataUseCase,
)
from app.core.auth import get_current_admin_entity
from app.core.middleware.rbac import RequireAuthenticated
from app.domain.admin_users.entities import AdminUser as AdminUserEntity
from app.infrastructure.custom_reports.repository_impl import CustomReportRepositoryImpl

from .dependencies import (
    get_custom_report_repository,
    get_create_custom_report_use_case,
    get_list_custom_reports_use_case,
    get_update_custom_report_use_case,
    get_generate_report_data_use_case,
    get_export_report_data_use_case,
    get_send_daily_report_emails_use_case,
)
from app.application.custom_reports.use_cases import SendDailyReportEmailsUseCase

router = APIRouter(prefix="/custom-reports", tags=["Custom Reports"])


# ============================================================================
# IMPORTANT: Specific routes MUST come before parameterized routes like /{report_id}
# ============================================================================

@router.get(
    "/available-columns",
    response_model=AvailableColumnsResponseDTO,
    summary="Get Available Columns",
    description="""Get list of available columns from aprima_charge_analysis table.

Returns all columns that can be selected for:
- **output_filters**: Columns to include in the report output
- **x_axis**: Column for grouping data (categorical/date columns recommended)
- **y_axis**: Column for aggregation (numeric columns recommended)

Each column includes:
- Column name (database field name)
- Display name (human-readable)
- Description
- Data type (string, numeric, date, integer)
- Category (financial, date, provider, etc.)
""",
    dependencies=[Depends(RequireAuthenticated)],
)
async def get_available_columns() -> AvailableColumnsResponseDTO:
    """Get available columns for custom reports."""
    try:
        use_case = GetAvailableColumnsUseCase(logger)
        return await use_case.execute()
    except Exception as e:
        logger.error(f"Error getting available columns: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get available columns: {str(e)}",
        )


# Keep old endpoint for backward compatibility
@router.get(
    "/available-tables",
    response_model=AvailableColumnsResponseDTO,
    summary="Get Available Columns (Deprecated)",
    description="**Deprecated**: Use /available-columns instead. Returns the same data.",
    dependencies=[Depends(RequireAuthenticated)],
    deprecated=True,
)
async def get_available_tables() -> AvailableColumnsResponseDTO:
    """Get available columns (deprecated, use /available-columns)."""
    return await get_available_columns()


@router.post(
    "/generate",
    response_model=ReportDataResponseDTO,
    summary="Generate Report Data",
    description="""Generate raw report data based on saved report configuration.

Queries the aprima_charge_analysis table and returns raw data rows.
No aggregation or formulas - returns data as-is from the table.

**Request Body:**
- `report_id`: ID of the saved custom report (required)
- `start_date`: Start date filter (ISO format: YYYY-MM-DD)
- `end_date`: End date filter (ISO format: YYYY-MM-DD)
- `additional_filters`: Additional column filters (e.g., {"provider": "Dr. Smith"})
- `limit`: Maximum records to return (default: 1000, max: 10000)

**Example:**
```json
{
    "report_id": 1,
    "start_date": "2025-01-01",
    "end_date": "2025-12-31",
    "limit": 500
}
```

**Response includes:**
- columns: List of column names
- column_labels: Display labels for columns
- rows: Raw data rows with column values
- total_records: Number of rows returned
- total_available: Total rows matching filters
""",
    dependencies=[Depends(RequireAuthenticated)],
)
async def generate_report_data(
    payload: GenerateReportDataDTO,
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: GenerateReportDataUseCase = Depends(get_generate_report_data_use_case),
) -> ReportDataResponseDTO:
    """Generate report data."""
    try:
        organization_id = None  # Can be extracted from current_user if needed
        return await use_case.execute(payload, organization_id)
    except ValueError as e:
        logger.warning(f"Validation error generating report data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error generating report data: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate report data: {str(e)}",
        )


@router.post(
    "/export/csv",
    summary="Export Report to CSV",
    description="""Export custom report data to CSV format.

**Request Body:**
- `report_id`: ID of the saved custom report (required)
- `start_date`: Start date filter (ISO format: YYYY-MM-DD)
- `end_date`: End date filter (ISO format: YYYY-MM-DD)
- `additional_filters`: Additional column filters
- `limit`: Maximum records to export (default: 1000, max: 10000)

**Returns:** CSV file download
""",
    dependencies=[Depends(RequireAuthenticated)],
    response_class=StreamingResponse,
)
async def export_report_csv(
    payload: GenerateReportDataDTO,
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: ExportReportDataUseCase = Depends(get_export_report_data_use_case),
):
    """Export report data to CSV. When send_email is True, email with attachment is sent to the logged-in user."""
    try:
        organization_id = None
        dto = payload
        if getattr(payload, "send_email", False) and current_user:
            # Send report email with attachment to the logged-in user
            recipient = str(current_user.email)
            if recipient:
                dto = payload.model_copy(update={"email_to": [recipient]})
        file_bytes, filename, content_type = await use_case.execute(
            dto=dto,
            export_format="csv",
            organization_id=organization_id,
        )
        
        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=content_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(file_bytes)),
            },
        )
    except ValueError as e:
        logger.warning(f"Validation error exporting report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error exporting report to CSV: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export report: {str(e)}",
        )


@router.post(
    "/generate-adhoc",
    response_model=ReportDataResponseDTO,
    summary="Generate Ad-Hoc Report Data",
    description="""Generate report data without saving a report configuration first.
    
    Useful for previewing data while configuring a report or for one-time exports.
    Takes explicit list of columns and filters.
    """,
    dependencies=[Depends(RequireAuthenticated)],
)
async def generate_adhoc_report_data(
    payload: AdHocGenerateReportDataDTO,
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: GenerateReportDataUseCase = Depends(get_generate_report_data_use_case),
) -> ReportDataResponseDTO:
    """Generate ad-hoc report data."""
    try:
        organization_id = None
        return await use_case.execute_adhoc(payload, organization_id)
    except Exception as e:
        logger.error(f"Error generating ad-hoc report data: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate ad-hoc report data: {str(e)}",
        )


@router.post(
    "/export-adhoc/csv",
    summary="Export Ad-Hoc Report to CSV",
    description="""Export custom report data to CSV without saving a report configuration first.
    Takes explicit list of columns and filters.
    """,
    dependencies=[Depends(RequireAuthenticated)],
    response_class=StreamingResponse,
)
async def export_adhoc_report_csv(
    payload: AdHocGenerateReportDataDTO,
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: ExportReportDataUseCase = Depends(get_export_report_data_use_case),
):
    """Export ad-hoc report data to CSV. When send_email is True, email is sent to the logged-in user."""
    try:
        dto = payload
        if getattr(payload, "send_email", False) and current_user:
            recipient = str(current_user.email)
            if recipient:
                dto = payload.model_copy(update={"email_to": [recipient]})
        file_bytes, filename, content_type = await use_case.execute(
            dto=dto,
            export_format="csv",
            organization_id=None,
        )
        
        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=content_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(file_bytes)),
            },
        )
    except Exception as e:
        logger.error(f"Error exporting ad-hoc report to CSV: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export ad-hoc report: {str(e)}",
        )


@router.post(
    "/export-adhoc/excel",
    summary="Export Ad-Hoc Report to Excel",
    description="""Export custom report data to Excel without saving a report configuration first.
    Takes explicit list of columns and filters.
    """,
    dependencies=[Depends(RequireAuthenticated)],
    response_class=StreamingResponse,
)
async def export_adhoc_report_excel(
    payload: AdHocGenerateReportDataDTO,
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: ExportReportDataUseCase = Depends(get_export_report_data_use_case),
):
    """Export ad-hoc report data to Excel. When send_email is True, email is sent to the logged-in user."""
    try:
        dto = payload
        if getattr(payload, "send_email", False) and current_user:
            recipient = str(current_user.email)
            if recipient:
                dto = payload.model_copy(update={"email_to": [recipient]})
        file_bytes, filename, content_type = await use_case.execute(
            dto=dto,
            export_format="xlsx",
            organization_id=None,
        )
        
        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=content_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(file_bytes)),
            },
        )
    except Exception as e:
        logger.error(f"Error exporting ad-hoc report to Excel: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export ad-hoc report: {str(e)}",
        )


@router.post(
    "/export/excel",
    summary="Export Report to Excel",
    description="""Export custom report data to Excel (XLSX) format.

**Request Body:**
- `report_id`: ID of the saved custom report (required)
- `start_date`: Start date filter (ISO format: YYYY-MM-DD)
- `end_date`: End date filter (ISO format: YYYY-MM-DD)
- `additional_filters`: Additional column filters
- `limit`: Maximum records to export (default: 1000, max: 10000)

**Returns:** Excel file download with:
- Report Data sheet with formatted data
- Report Info sheet with metadata and filters
""",
    dependencies=[Depends(RequireAuthenticated)],
    response_class=StreamingResponse,
)
async def export_report_excel(
    payload: GenerateReportDataDTO,
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: ExportReportDataUseCase = Depends(get_export_report_data_use_case),
):
    """Export report data to Excel. When send_email is True, email is sent to the logged-in user."""
    try:
        organization_id = None
        dto = payload
        if getattr(payload, "send_email", False) and current_user:
            recipient = str(current_user.email)
            if recipient:
                dto = payload.model_copy(update={"email_to": [recipient]})
        file_bytes, filename, content_type = await use_case.execute(
            dto=dto,
            export_format="xlsx",
            organization_id=organization_id,
        )
        
        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=content_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(file_bytes)),
            },
        )
    except ValueError as e:
        logger.warning(f"Validation error exporting report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error exporting report to Excel: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export report: {str(e)}",
        )


@router.get(
    "/export/{report_id}/csv",
    summary="Export Report to CSV (GET)",
    description="""Export custom report data to CSV format using GET request.

**Path Parameters:**
- `report_id`: ID of the saved custom report

**Query Parameters:**
- `start_date`: Start date filter (ISO format: YYYY-MM-DD)
- `end_date`: End date filter (ISO format: YYYY-MM-DD)
- `limit`: Maximum records to export (default: 1000, max: 10000)

**Returns:** CSV file download
""",
    dependencies=[Depends(RequireAuthenticated)],
    response_class=StreamingResponse,
)
async def export_report_csv_get(
    report_id: int,
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    limit: int = Query(1000, ge=1, le=10000, description="Max records to export"),
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: ExportReportDataUseCase = Depends(get_export_report_data_use_case),
):
    """Export report data to CSV using GET."""
    try:
        dto = GenerateReportDataDTO(
            report_id=report_id,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
        )
        
        file_bytes, filename, content_type = await use_case.execute(
            dto=dto,
            export_format="csv",
            organization_id=None,
        )
        
        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=content_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(file_bytes)),
            },
        )
    except ValueError as e:
        logger.warning(f"Validation error exporting report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error exporting report to CSV: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export report: {str(e)}",
        )


@router.get(
    "/export/{report_id}/excel",
    summary="Export Report to Excel (GET)",
    description="""Export custom report data to Excel format using GET request.

**Path Parameters:**
- `report_id`: ID of the saved custom report

**Query Parameters:**
- `start_date`: Start date filter (ISO format: YYYY-MM-DD)
- `end_date`: End date filter (ISO format: YYYY-MM-DD)
- `limit`: Maximum records to export (default: 1000, max: 10000)

**Returns:** Excel file download
""",
    dependencies=[Depends(RequireAuthenticated)],
    response_class=StreamingResponse,
)
async def export_report_excel_get(
    report_id: int,
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    limit: int = Query(1000, ge=1, le=10000, description="Max records to export"),
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: ExportReportDataUseCase = Depends(get_export_report_data_use_case),
):
    """Export report data to Excel using GET."""
    try:
        dto = GenerateReportDataDTO(
            report_id=report_id,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
        )
        
        file_bytes, filename, content_type = await use_case.execute(
            dto=dto,
            export_format="xlsx",
            organization_id=None,
        )
        
        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=content_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(file_bytes)),
            },
        )
    except ValueError as e:
        logger.warning(f"Validation error exporting report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error exporting report to Excel: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export report: {str(e)}",
        )


@router.post(
    "/",
    response_model=CustomReportResponseDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Create Custom Report",
    description="""Create a new custom report configuration.

**Request Body:**
- `report_name`: Name for the report
- `output_filters`: List of column names to include in output
- `x_axis`: Column name for X-axis (grouping)
- `y_axis`: Column name for Y-axis (aggregation)
- `organization_id`: Optional organization ID
- `configuration`: Optional additional settings

**Example:**
```json
{
    "report_name": "Revenue by Provider",
    "output_filters": ["provider", "procedure_charge", "insurance_payment"],
    "x_axis": "provider",
    "y_axis": "procedure_charge"
}
```
""",
    dependencies=[Depends(RequireAuthenticated)],
)
async def create_custom_report(
    payload: CreateCustomReportDTO,
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: CreateCustomReportUseCase = Depends(get_create_custom_report_use_case),
) -> CustomReportResponseDTO:
    """Create a new custom report."""
    try:
        user_id = current_user.id if current_user else 0
        organization_id = payload.organization_id or 0
        
        return await use_case.execute(payload, user_id, organization_id)
    except ValueError as e:
        logger.warning(f"Validation error creating custom report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error creating custom report: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create custom report: {str(e)}",
        )


@router.get(
    "/",
    response_model=CustomReportListResponseDTO,
    summary="List Custom Reports",
    description="""List all custom reports.

**Query Parameters:**
- `organization_id`: Filter by organization ID
- `include_inactive`: Include inactive reports (default: false)
""",
    dependencies=[Depends(RequireAuthenticated)],
)
async def list_custom_reports(
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    include_inactive: bool = Query(False, description="Include inactive reports"),
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: ListCustomReportsUseCase = Depends(get_list_custom_reports_use_case),
) -> CustomReportListResponseDTO:
    """List custom reports."""
    try:
        user_id = current_user.id if current_user else None
        return await use_case.execute(
            organization_id=organization_id,
            user_id=user_id,
            include_inactive=include_inactive,
        )
    except Exception as e:
        logger.error(f"Error listing custom reports: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list custom reports: {str(e)}",
        )


# ============================================================================
# Parameterized routes MUST come LAST
# ============================================================================

@router.get(
    "/{report_id}",
    response_model=CustomReportResponseDTO,
    summary="Get Custom Report",
    description="Get a specific custom report by ID.",
    dependencies=[Depends(RequireAuthenticated)],
)
async def get_custom_report(
    report_id: int,
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    repository: CustomReportRepositoryImpl = Depends(get_custom_report_repository),
) -> CustomReportResponseDTO:
    """Get a custom report by ID."""
    try:
        async with repository._unit_of_work:
            report = await repository.get_by_id(report_id)
            
            if not report:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Custom report with ID {report_id} not found",
                )
            
            return CustomReportResponseDTO(
                id=report.id,
                report_name=report.report_name,
                output_filters=report.output_filters,
                x_axis=report.x_axis,
                y_axis=report.y_axis,
                organization_id=report.organization_id,
                created_by=report.created_by,
                configuration=report.configuration,
                is_active=report.is_active,
                send_email_daily=getattr(report, "send_email_daily", False),
                created_at=report.created_at,
                updated_at=report.updated_at,
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting custom report: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get custom report: {str(e)}",
        )


@router.post(
    "/send-daily-emails",
    summary="Send daily report emails",
    description="Send report emails for all custom reports that have send_email_daily=true. Call this at the scheduled time (e.g. 11:00 AM CST) via cron or scheduler. Returns counts of sent, skipped, and any errors.",
    dependencies=[Depends(RequireAuthenticated)],
)
async def send_daily_report_emails(
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: SendDailyReportEmailsUseCase = Depends(get_send_daily_report_emails_use_case),
):
    """Trigger daily report email delivery for reports with send_email_daily=true."""
    try:
        result = await use_case.execute()
        return result
    except Exception as e:
        logger.error(f"Error sending daily report emails: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send daily report emails: {str(e)}",
        )


@router.patch(
    "/{report_id}",
    response_model=CustomReportResponseDTO,
    summary="Update Custom Report",
    description="Update a custom report (e.g. set send_email_daily=true so the report is sent by email every day at the scheduled time).",
    dependencies=[Depends(RequireAuthenticated)],
)
async def update_custom_report(
    report_id: int,
    payload: UpdateCustomReportDTO,
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    use_case: UpdateCustomReportUseCase = Depends(get_update_custom_report_use_case),
) -> CustomReportResponseDTO:
    """Update a custom report. Set send_email_daily=true to receive this report by email every day."""
    try:
        return await use_case.execute(report_id, payload)
    except ValueError as e:
        logger.warning(f"Validation error updating custom report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error updating custom report: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update custom report: {str(e)}",
        )


@router.delete(
    "/{report_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Custom Report",
    description="Delete a custom report by ID.",
    dependencies=[Depends(RequireAuthenticated)],
)
async def delete_custom_report(
    report_id: int,
    current_user: AdminUserEntity = Depends(get_current_admin_entity),
    repository: CustomReportRepositoryImpl = Depends(get_custom_report_repository),
):
    """Delete a custom report by ID."""
    try:
        async with repository._unit_of_work:
            report = await repository.get_by_id(report_id)
            
            if not report:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Custom report with ID {report_id} not found",
                )
            
            await repository.delete(report_id)
            await repository._unit_of_work.commit()
            
            logger.info(f"Deleted custom report {report_id}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting custom report: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete custom report: {str(e)}",
        )
