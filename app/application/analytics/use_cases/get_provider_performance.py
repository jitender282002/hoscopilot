"""Use case for getting provider performance from Aprima data."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import List

from sqlalchemy import func, and_, select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.analytics.dto.request import AnalyticsOrganizationFilterDTO
from app.application.analytics.dto.response import (
    ProviderPerformanceResponseDTO,
    ProviderDataPointDTO,
)
from app.application.analytics.services.provider_resolution import resolve_provider_names
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.db.models.aprema.charge_analysis import ChargeAnalysisAcuronModel
from app.infrastructure.db.unit_of_work import get_current_session

from loguru import logger


class GetProviderPerformanceUseCase:
    """Use case for getting provider performance from Aprima data."""

    def __init__(self, unit_of_work: UnitOfWork, logger_instance=None):
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(
        self, filters: AnalyticsOrganizationFilterDTO
    ) -> ProviderPerformanceResponseDTO:
        """Get provider performance."""
        try:
            async with self._unit_of_work:
                session = get_current_session()
                if not session:
                    raise RuntimeError("No active database session")

                # Set date range - default to latest available data if not provided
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
                    # Default to last 30 days of available data
                    start_date = end_date - timedelta(days=30)

                # Build conditions
                conditions = []
                # Note: organization_id might not exist in aprima_charge_analysis
                # if filters.organization_id:
                #     conditions.append(ChargeAnalysisAcuronModel.organization_id == filters.organization_id)
                conditions.append(ChargeAnalysisAcuronModel.service_date_start >= start_date)
                conditions.append(ChargeAnalysisAcuronModel.service_date_start <= end_date)

                # Get provider performance data
                visits = await self._get_visits_by_provider(session, conditions)
                revenue_per_visit = await self._get_revenue_per_visit(session, conditions)
                gcr_percentage = await self._get_gcr_by_provider(session, conditions)

                # Resolve provider UIDs to names via aprima_provider when available
                all_uids = list({
                    p.provider for p in (visits + revenue_per_visit + gcr_percentage)
                    if p.provider and p.provider != "Unknown"
                })
                name_map = await resolve_provider_names(session, all_uids) if all_uids else {}

                def _label(p: str) -> str:
                    return name_map.get(p, p) if p else "Unknown"

                return ProviderPerformanceResponseDTO(
                    visits=[ProviderDataPointDTO(provider=_label(p.provider), value=p.value) for p in visits],
                    revenue_per_visit=[ProviderDataPointDTO(provider=_label(p.provider), value=p.value) for p in revenue_per_visit],
                    gcr_percentage=[ProviderDataPointDTO(provider=_label(p.provider), value=p.value) for p in gcr_percentage],
                    current_unit="USD",
                )

        except ProgrammingError as e:
            err_msg = str(getattr(e, "orig", e) or e)
            if "does not exist" in err_msg:
                self._logger.warning(
                    "Aprima table/view not found; returning empty provider performance. %s",
                    err_msg[:200],
                )
                return ProviderPerformanceResponseDTO(
                    visits=[], revenue_per_visit=[], gcr_percentage=[],
                    current_unit="USD",
                )
            self._logger.error(f"Error getting provider performance: {str(e)}", exc_info=True)
            raise
        except Exception as e:
            self._logger.error(f"Error getting provider performance: {str(e)}", exc_info=True)
            raise

    async def _get_visits_by_provider(
        self, session: AsyncSession, conditions: list
    ) -> List[ProviderDataPointDTO]:
        """Get number of visits per provider."""
        stmt = (
            select(
                ChargeAnalysisAcuronModel.provider,
                func.count(func.distinct(ChargeAnalysisAcuronModel.superbill_id)).label("count"),
            )
            .where(and_(*conditions))
            .group_by(ChargeAnalysisAcuronModel.provider)
            .order_by(func.count(func.distinct(ChargeAnalysisAcuronModel.superbill_id)).desc())
        )
        
        result = await session.execute(stmt)
        return [
            ProviderDataPointDTO(provider=row.provider or "Unknown", value=float(row.count))
            for row in result.all()
        ]

    async def _get_revenue_per_visit(
        self, session: AsyncSession, conditions: list
    ) -> List[ProviderDataPointDTO]:
        """Get revenue per visit by provider."""
        stmt = (
            select(
                ChargeAnalysisAcuronModel.provider,
                func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0)).label("total_charges"),
                func.count(func.distinct(ChargeAnalysisAcuronModel.superbill_id)).label("visit_count"),
            )
            .where(and_(*conditions))
            .group_by(ChargeAnalysisAcuronModel.provider)
        )
        
        result = await session.execute(stmt)
        return [
            ProviderDataPointDTO(
                provider=row.provider or "Unknown",
                value=float((float(row.total_charges or 0) / float(row.visit_count or 1)) if float(row.visit_count or 0) > 0 else 0.0),
            )
            for row in result.all()
        ]

    async def _get_gcr_by_provider(
        self, session: AsyncSession, conditions: list
    ) -> List[ProviderDataPointDTO]:
        """Get GCR percentage by provider."""
        stmt = (
            select(
                ChargeAnalysisAcuronModel.provider,
                func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0)).label("total_charges"),
                func.sum(
                    func.coalesce(ChargeAnalysisAcuronModel.insurance_payment, 0) + 
                    func.coalesce(ChargeAnalysisAcuronModel.patient_payment, 0)
                ).label("total_payments"),
            )
            .where(and_(*conditions))
            .group_by(ChargeAnalysisAcuronModel.provider)
        )
        
        result = await session.execute(stmt)
        return [
            ProviderDataPointDTO(
                provider=row.provider or "Unknown",
                value=float(
                    (float(row.total_payments or 0) / float(row.total_charges or 1) * 100) if float(row.total_charges or 0) > 0 else 0.0
                ),
            )
            for row in result.all()
        ]

