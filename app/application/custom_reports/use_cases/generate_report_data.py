"""Use case for generating custom report data - raw data without formulas."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from loguru import logger

from app.application.analytics.services.provider_resolution import resolve_provider_names
from app.application.analytics.services.person_resolution import resolve_person_names
from app.application.analytics.services.site_resolution import resolve_service_site_names
from app.application.custom_reports.dto.request import GenerateReportDataDTO, AdHocGenerateReportDataDTO
from app.application.custom_reports.dto.response import ReportDataResponseDTO
from app.application.custom_reports.constants import CHARGE_ANALYSIS_COLUMNS
from app.domain.custom_reports.interfaces import CustomReportRepositoryInterface
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

# Import the model
from app.infrastructure.db.models.aprema.charge_analysis import ChargeAnalysisAcuronModel


class GenerateReportDataUseCase:
    """Use case for generating raw report data directly from aprima_charge_analysis table."""

    def __init__(
        self,
        repository: CustomReportRepositoryInterface,
        unit_of_work: UnitOfWork,
        logger_instance: Any = None,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        # Always use loguru logger for consistent logging
        self._logger = logger
        self._logger_instance = logger_instance

    async def execute(
        self, dto: GenerateReportDataDTO, organization_id: Optional[int] = None
    ) -> ReportDataResponseDTO:
        """
        Generate raw report data based on custom report configuration.
        
        Returns raw column data from aprima_charge_analysis table based on
        the output_filters columns selected in the report configuration.
        No aggregation or formulas - just direct data as-is.

        Args:
            dto: GenerateReportDataDTO with report ID and filters
            organization_id: Optional organization ID for filtering

        Returns:
            ReportDataResponseDTO with raw data rows
        """
        try:
            async with self._unit_of_work:
                # Get the custom report configuration
                report = await self._repository.get_by_id(dto.report_id)
                if not report:
                    raise ValueError(f"Custom report with ID {dto.report_id} not found")

                # Columns to select - use output_filters from report
                columns_to_select = report.output_filters
                
                # Also include x_axis and y_axis if not already in output_filters
                if report.x_axis and report.x_axis not in columns_to_select:
                    columns_to_select = [report.x_axis] + columns_to_select
                if report.y_axis and report.y_axis not in columns_to_select:
                    columns_to_select.append(report.y_axis)

                return await self._generate_data(
                    columns=columns_to_select,
                    start_date_str=dto.start_date,
                    end_date_str=dto.end_date,
                    additional_filters=dto.additional_filters or {},
                    limit=dto.limit or 1000,
                    report_id=report.id or 0,
                    report_name=report.report_name,
                )

        except ValueError as e:
            self._logger.warning(f"Validation error generating report data: {str(e)}")
            raise
        except Exception as e:
            self._logger.error(f"Error generating report data: {str(e)}", exc_info=True)
            raise

    async def execute_adhoc(
        self, dto: AdHocGenerateReportDataDTO, organization_id: Optional[int] = None
    ) -> ReportDataResponseDTO:
        """
        Generate report data without requiring a saved report configuration.
        
        Args:
            dto: AdHocGenerateReportDataDTO with explicit columns and filters
            organization_id: Optional organization ID
            
        Returns:
            ReportDataResponseDTO
        """
        try:
            async with self._unit_of_work:
                return await self._generate_data(
                    columns=dto.output_filters,
                    start_date_str=dto.start_date,
                    end_date_str=dto.end_date,
                    additional_filters=dto.additional_filters or {},
                    limit=dto.limit or 1000,
                    report_id=0,
                    report_name=dto.report_name,
                )
        except Exception as e:
            self._logger.error(f"Error generating ad-hoc report data: {str(e)}", exc_info=True)
            raise

    async def _generate_data(
        self,
        columns: List[str],
        start_date_str: Optional[str],
        end_date_str: Optional[str],
        additional_filters: Dict[str, Any],
        limit: int,
        report_id: int,
        report_name: str,
    ) -> ReportDataResponseDTO:
        """Internal helper to shared logic for data generation."""
        session = self._unit_of_work.session

        # Parse date filters
        start_date = None
        end_date = None
        if start_date_str:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        if end_date_str:
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()

        # Generate raw data
        rows, total_available = await self._get_raw_data(
            session=session,
            columns=columns,
            start_date=start_date,
            end_date=end_date,
            additional_filters=additional_filters,
            limit=limit,
        )

        # Resolve UIDs to names using aprima tables when columns are present
        columns, column_labels, rows = await self._enrich_with_resolved_names(
            session=session, columns=columns, rows=rows
        )

        self._logger.info(
            f"Generated report data for '{report_name}': {len(rows)} rows"
        )

        return ReportDataResponseDTO(
            report_id=report_id,
            report_name=report_name,
            columns=columns,
            column_labels=column_labels,
            rows=rows,
            total_records=len(rows),
            total_available=total_available,
            filters_applied={
                "start_date": start_date_str,
                "end_date": end_date_str,
                "additional_filters": additional_filters,
            },
            generated_at=datetime.now(),
        )

    async def _get_raw_data(
        self,
        session: AsyncSession,
        columns: List[str],
        start_date: Optional[date],
        end_date: Optional[date],
        additional_filters: Dict[str, Any],
        limit: int,
    ) -> tuple[List[Dict[str, Any]], int]:
        """Get raw data rows from the table."""
        
        # Build list of column objects to select
        select_columns = []
        for col_name in columns:
            column = getattr(ChargeAnalysisAcuronModel, col_name, None)
            if column is None:
                raise ValueError(f"Invalid column: {col_name}")
            select_columns.append(column)

        # Build WHERE conditions
        conditions = []
        
        # Date filters (use service_date_start by default)
        if start_date:
            conditions.append(ChargeAnalysisAcuronModel.service_date_start >= start_date)
        if end_date:
            conditions.append(ChargeAnalysisAcuronModel.service_date_start <= end_date)
        
        # Additional filters
        for filter_key, filter_value in additional_filters.items():
            filter_column = getattr(ChargeAnalysisAcuronModel, filter_key, None)
            if filter_column is not None and filter_value is not None:
                conditions.append(filter_column == filter_value)

        # Build the query
        where_clause = and_(*conditions) if conditions else True
        
        stmt = (
            select(*select_columns)
            .where(where_clause)
            .order_by(ChargeAnalysisAcuronModel.service_date_start.desc())
            .limit(limit)
        )

        result = await session.execute(stmt)
        db_rows = result.all()

        # Get total count
        count_stmt = (
            select(func.count())
            .select_from(ChargeAnalysisAcuronModel)
            .where(where_clause)
        )
        total_available = await session.scalar(count_stmt) or 0

        # Convert to list of dicts with proper formatting
        rows = []
        for db_row in db_rows:
            row_dict = {}
            for i, col_name in enumerate(columns):
                value = db_row[i]
                # Format values based on type
                row_dict[col_name] = self._format_value(value, col_name)
            rows.append(row_dict)

        return rows, total_available

    async def _enrich_with_resolved_names(
        self,
        session: AsyncSession,
        columns: List[str],
        rows: List[Dict[str, Any]],
    ) -> tuple[List[str], Dict[str, str], List[Dict[str, Any]]]:
        """When provider, patient_id, or service_site are in columns, resolve UIDs to names and add *_name columns."""
        out_columns = list(columns)
        column_labels = {c: CHARGE_ANALYSIS_COLUMNS.get(c, {}).get("display_name", c) for c in columns}

        if not rows:
            return out_columns, column_labels, rows

        # Provider -> provider_name via aprima_provider
        if "provider" in columns:
            uids = list({r.get("provider") for r in rows if r.get("provider")})
            name_map = await resolve_provider_names(session, uids) if uids else {}
            for r in rows:
                r["provider_name"] = name_map.get(r.get("provider"), r.get("provider")) or r.get("provider")
            if "provider_name" not in out_columns:
                out_columns.append("provider_name")
            column_labels["provider_name"] = "Provider Name"

        # patient_id -> patient_name via aprima_person
        if "patient_id" in columns:
            uids = list({r.get("patient_id") for r in rows if r.get("patient_id")})
            name_map = await resolve_person_names(session, uids) if uids else {}
            for r in rows:
                r["patient_name"] = name_map.get(r.get("patient_id"), r.get("patient_id")) or r.get("patient_id")
            if "patient_name" not in out_columns:
                out_columns.append("patient_name")
            column_labels["patient_name"] = "Patient Name"

        # service_site -> service_site_name via aprima_list_service_site
        if "service_site" in columns:
            uids = list({r.get("service_site") for r in rows if r.get("service_site")})
            name_map = await resolve_service_site_names(session, uids) if uids else {}
            for r in rows:
                r["service_site_name"] = name_map.get(r.get("service_site"), r.get("service_site")) or r.get("service_site")
            if "service_site_name" not in out_columns:
                out_columns.append("service_site_name")
            column_labels["service_site_name"] = "Service Site Name"

        return out_columns, column_labels, rows

    def _format_value(self, value: Any, column_name: str) -> Any:
        """Format a value for JSON response."""
        if value is None:
            return None
        
        # Get column info
        col_info = CHARGE_ANALYSIS_COLUMNS.get(column_name, {})
        data_type = col_info.get("data_type", "string")
        
        # Handle different types
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(value, date):
            return value.strftime("%Y-%m-%d")
        elif isinstance(value, Decimal):
            return float(value)
        elif data_type == "numeric" and isinstance(value, (int, float)):
            return round(float(value), 2)
        else:
            return value
