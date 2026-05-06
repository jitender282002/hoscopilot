"""Use case for getting unbilled claims summary from Aprima data."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import List

from sqlalchemy import func, and_, select, or_
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.analytics.dto.request import AnalyticsOrganizationFilterDTO
from app.application.analytics.dto.response import (
    UnbilledClaimSummaryResponseDTO,
    TimeSeriesDataPointDTO,
)
from app.application.analytics.services.provider_resolution import resolve_provider_names
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.db.models.aprema.charge_analysis import ChargeAnalysisAcuronModel
from app.infrastructure.db.models.aprema.appointment_report import AppointmentReportAcuronModel
from app.infrastructure.db.models.aprema.service_site import ServiceSiteAcuronModel
from app.infrastructure.db.unit_of_work import get_current_session
from sqlalchemy import text

from loguru import logger


class GetUnbilledClaimsSummaryUseCase:
    """Use case for getting unbilled claims summary from Aprima data."""

    def __init__(self, unit_of_work: UnitOfWork, logger_instance=None):
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(
        self, filters: AnalyticsOrganizationFilterDTO
    ) -> UnbilledClaimSummaryResponseDTO:
        """Get unbilled claims summary."""
        try:
            async with self._unit_of_work:
                session = get_current_session()
                if not session:
                    raise RuntimeError("No active database session")

                # Set date range - default to full year of available data if not provided
                if filters.end_date:
                    end_date = filters.end_date
                else:
                    # Get the latest date from the data
                    latest_date_stmt = select(func.max(ChargeAnalysisAcuronModel.service_date_start))
                    latest_date_result = await session.scalar(latest_date_stmt)
                    end_date = latest_date_result.date() if latest_date_result else date.today()
                
                if filters.start_date:
                    start_date = filters.start_date
                else:
                    # Default to full year (12 months) of available data for monthly charts
                    start_date = end_date - timedelta(days=365)

                # Build conditions
                conditions = []
                # Note: organization_id might not exist in aprima_charge_analysis
                # if filters.organization_id:
                #     conditions.append(ChargeAnalysisAcuronModel.organization_id == filters.organization_id)
                conditions.append(ChargeAnalysisAcuronModel.service_date_start >= start_date)
                conditions.append(ChargeAnalysisAcuronModel.service_date_start <= end_date)

                # Get unbilled claims data
                provider_vs_charts_open = await self._get_provider_vs_charts_open(session, conditions)
                provider_vs_ready_to_bill = await self._get_provider_vs_ready_to_bill(session, conditions)
                provider_vs_average_lag = await self._get_provider_vs_average_lag(session, conditions)
                # Enhanced: Get waiting list data
                waiting_list_by_provider = await self._get_waiting_list_by_provider(session)

                return UnbilledClaimSummaryResponseDTO(
                    provider_vs_charts_open=provider_vs_charts_open,
                    provider_vs_ready_to_bill=provider_vs_ready_to_bill,
                    provider_vs_average_lag=provider_vs_average_lag,
                )

        except ProgrammingError as e:
            err_msg = str(getattr(e, "orig", e) or e)
            if "does not exist" in err_msg:
                self._logger.warning(
                    "Aprima table/view not found; returning empty unbilled claims summary. %s",
                    err_msg[:200],
                )
                return UnbilledClaimSummaryResponseDTO(
                    provider_vs_charts_open=[],
                    provider_vs_ready_to_bill=[],
                    provider_vs_average_lag=[],
                )
            self._logger.error(f"Error getting unbilled claims summary: {str(e)}", exc_info=True)
            raise
        except Exception as e:
            self._logger.error(f"Error getting unbilled claims summary: {str(e)}", exc_info=True)
            raise

    async def _get_provider_vs_charts_open(
        self, session: AsyncSession, conditions: list
    ) -> List[TimeSeriesDataPointDTO]:
        """Get charts open over time (monthly)."""
        # Charts open = claims that are not yet billed (unbilled claims)
        # Unbilled = status indicates pending/open (not "Complete")
        # Group by month (service_date_start) for monthly chart
        unbilled_conditions = conditions + [
            ChargeAnalysisAcuronModel.superbill_status_name.isnot(None),
            ChargeAnalysisAcuronModel.superbill_status_name != "Complete",
            ChargeAnalysisAcuronModel.superbill_status_name.notilike("%complete%"),
        ]
        
        # Use date_trunc with alias to avoid GROUP BY issues
        date_trunc_expr = func.date_trunc('month', ChargeAnalysisAcuronModel.service_date_start)
        
        stmt = (
            select(
                date_trunc_expr.label("date"),
                func.count(func.distinct(ChargeAnalysisAcuronModel.superbill_id)).label("count"),
            )
            .where(and_(*unbilled_conditions))
            .group_by(date_trunc_expr)
            .order_by(date_trunc_expr)
        )
        
        result = await session.execute(stmt)
        return [
            TimeSeriesDataPointDTO(
                date=row.date.date() if hasattr(row.date, 'date') else row.date if row.date else date.today(),
                value=float(row.count or 0)
            )
            for row in result.all()
        ]

    async def _get_provider_vs_ready_to_bill(
        self, session: AsyncSession, conditions: list
    ) -> List[TimeSeriesDataPointDTO]:
        """Get ready to bill over time (monthly)."""
        # Ready to bill = claims that are ready to be billed
        # Based on actual status values: "Office Review", "Pending", or statuses indicating ready
        # Group by month (service_date_start) for monthly chart
        ready_to_bill_conditions = conditions + [
            ChargeAnalysisAcuronModel.superbill_status_name.isnot(None),
            or_(
                ChargeAnalysisAcuronModel.superbill_status_name.ilike("%office review%"),
                ChargeAnalysisAcuronModel.superbill_status_name.ilike("%pending%"),
                ChargeAnalysisAcuronModel.superbill_status_name.ilike("%review%")
            )
        ]
        
        # Use date_trunc with alias to avoid GROUP BY issues
        date_trunc_expr = func.date_trunc('month', ChargeAnalysisAcuronModel.service_date_start)
        
        stmt = (
            select(
                date_trunc_expr.label("date"),
                func.count(func.distinct(ChargeAnalysisAcuronModel.superbill_id)).label("count"),
            )
            .where(and_(*ready_to_bill_conditions))
            .group_by(date_trunc_expr)
            .order_by(date_trunc_expr)
        )
        
        result = await session.execute(stmt)
        return [
            TimeSeriesDataPointDTO(
                date=row.date.date() if hasattr(row.date, 'date') else row.date if row.date else date.today(),
                value=float(row.count or 0)
            )
            for row in result.all()
        ]

    async def _get_provider_vs_average_lag(
        self, session: AsyncSession, conditions: list
    ) -> List[TimeSeriesDataPointDTO]:
        """Get average lag over time (monthly)."""
        # Average Lag = Number of days between service_date_start and posting_date
        # Group by month (service_date_start) for monthly chart
        lag_conditions = conditions + [
            ChargeAnalysisAcuronModel.service_date_start.isnot(None),
            ChargeAnalysisAcuronModel.posting_date.isnot(None),
        ]
        
        # Use date_trunc with alias to avoid GROUP BY issues
        date_trunc_expr = func.date_trunc('month', ChargeAnalysisAcuronModel.service_date_start)
        
        stmt = (
            select(
                date_trunc_expr.label("date"),
                func.avg(
                    func.extract("day", ChargeAnalysisAcuronModel.posting_date - ChargeAnalysisAcuronModel.service_date_start)
                ).label("avg_lag"),
            )
            .where(and_(*lag_conditions))
            .group_by(date_trunc_expr)
            .order_by(date_trunc_expr)
        )
        
        result = await session.execute(stmt)
        return [
            TimeSeriesDataPointDTO(
                date=row.date.date() if hasattr(row.date, 'date') else row.date if row.date else date.today(),
                value=float(row.avg_lag or 0.0)
            )
            for row in result.all()
        ]

    async def _get_waiting_list_by_provider(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get waiting list count by provider from aprima_waiting_list_details. Resolves provider UIDs to names via aprima_provider when available."""
        try:
            stmt = text("""
                SELECT COALESCE(provideruid::text, 'Unknown') AS provider, COUNT(*) AS count
                FROM aprima_waiting_list_details
                WHERE provideruid IS NOT NULL
                GROUP BY provideruid
                ORDER BY count DESC
            """)
            result = await session.execute(stmt)
            rows = result.all()
            uids = [r.provider for r in rows if r.provider and r.provider != "Unknown"]
            name_map = await resolve_provider_names(session, uids) if uids else {}
            return [
                {"provider": name_map.get(r.provider, r.provider) or "Unknown", "value": float(r.count)}
                for r in rows
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch waiting list data: {str(e)}")
            return []

