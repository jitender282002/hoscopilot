"""Use case for getting KPIs from Aprima data."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import Date, cast, func, and_, select, case, true
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import ProgrammingError

from app.application.analytics.dto.request import AnalyticsOrganizationFilterDTO
from app.application.analytics.dto.response import KPIDTO, KPIsResponseDTO
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.db.models.aprema.charge_analysis import ChargeAnalysisAcuronModel
from app.infrastructure.db.models.aprema.visit_excell import VisitExcellAcuronModel
from app.infrastructure.db.unit_of_work import get_current_session
from sqlalchemy import text

from loguru import logger

class GetKPIsUseCase:
    """Use case for getting Key Performance Indicators from Aprima data."""

    def __init__(self, unit_of_work: UnitOfWork, logger_instance=None):
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(self, filters: AnalyticsOrganizationFilterDTO) -> KPIsResponseDTO:
        """Get KPIs based on Aprima data and formulas."""
        try:
            async with self._unit_of_work:
                session = get_current_session()
                if not session:
                    raise RuntimeError("No active database session")

                # No date params or all_data=true → accumulated data (no date filter).
                # Otherwise use only the date(s) the user provided.
                no_date_filter = (
                    getattr(filters, "all_data", False)
                    or (not filters.start_date and not filters.end_date)
                )
                if no_date_filter:
                    # Accumulated data: get period from actual data for display
                    min_max_stmt = select(
                        func.min(ChargeAnalysisAcuronModel.service_date_start),
                        func.max(ChargeAnalysisAcuronModel.service_date_start),
                    )
                    min_max_row = (await session.execute(min_max_stmt)).first()
                    if min_max_row and min_max_row[0] and min_max_row[1]:
                        start_date = min_max_row[0].date() if hasattr(min_max_row[0], "date") else min_max_row[0]
                        end_date = min_max_row[1].date() if hasattr(min_max_row[1], "date") else min_max_row[1]
                    else:
                        start_date = date.today() - timedelta(days=365 * 10)
                        end_date = date.today()
                    conditions = [true()]
                    prev_conditions = [true()]
                    prev_start_date = start_date
                    prev_end_date = end_date
                else:
                    # User provided at least one date: use only what they sent
                    if filters.start_date and filters.end_date:
                        start_date = filters.start_date
                        end_date = filters.end_date
                    elif filters.start_date:
                        start_date = filters.start_date
                        end_date = date.today()
                    else:
                        end_date = filters.end_date
                        # Only end_date: start = min from data so range is "all up to end_date"
                        min_stmt = select(func.min(ChargeAnalysisAcuronModel.service_date_start))
                        min_result = await session.scalar(min_stmt)
                        start_date = (
                            min_result.date() if hasattr(min_result, "date") else min_result
                        ) if min_result else end_date

                    period_days = (end_date - start_date).days
                    prev_start_date = start_date - timedelta(days=period_days)
                    prev_end_date = start_date - timedelta(days=1)

                    conditions = [
                        ChargeAnalysisAcuronModel.service_date_start >= start_date,
                        ChargeAnalysisAcuronModel.service_date_start <= end_date,
                    ]
                    prev_conditions = [
                        ChargeAnalysisAcuronModel.service_date_start >= prev_start_date,
                        ChargeAnalysisAcuronModel.service_date_start <= prev_end_date,
                    ]

                # Calculate KPIs for current period
                kpis = await self._calculate_kpis(session, conditions, prev_conditions, start_date, end_date, prev_start_date, prev_end_date)

                # Enhanced: Get patient recall metrics (skip date filter when all_data)
                recall_metrics = await self._get_patient_recall_metrics(
                    session,
                    start_date or date.today() - timedelta(days=365),
                    end_date or date.today(),
                )

                return KPIsResponseDTO(
                    kpis=kpis,
                    period_start=start_date,
                    period_end=end_date,
                    current_unit="USD",
                )

        except ProgrammingError as e:
            # Table/view aprima_charge_analysis may not exist yet (e.g. client uses a view from existing tables)
            err_msg = str(getattr(e, "orig", e) or e)
            if "does not exist" in err_msg:
                self._logger.warning(
                    "aprima_charge_analysis table/view not found; returning empty KPIs. "
                    "Create the table or view (see docs/USE_EXISTING_TABLES_VIEW.sql) to enable metrics."
                )
                return self._empty_kpis_response(filters)
            self._logger.error(f"Error calculating KPIs: {str(e)}", exc_info=True)
            raise
        except Exception as e:
            self._logger.error(f"Error calculating KPIs: {str(e)}", exc_info=True)
            raise

    async def _calculate_kpis(
        self,
        session: AsyncSession,
        current_conditions: list,
        prev_conditions: list,
        start_date: date,
        end_date: date,
        prev_start_date: date,
        prev_end_date: date,
    ) -> list[KPIDTO]:
        """Calculate all KPIs."""
        kpis = []

        # 1. Total Charges (procedure_charge)
        total_charges = await self._get_sum(session, ChargeAnalysisAcuronModel.procedure_charge, current_conditions) or 0.0
        prev_total_charges = await self._get_sum(session, ChargeAnalysisAcuronModel.procedure_charge, prev_conditions) or 0.0
        kpis.append(self._create_kpi("Total Charges", total_charges, prev_total_charges, "$"))

        # 2. Total Payments (insurance_payment + patient_payment)
        total_payments_stmt = select(
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.insurance_payment), 0) + 
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.patient_payment), 0)
        ).where(and_(*current_conditions))
        total_payments = float(await session.scalar(total_payments_stmt) or 0.0)
        
        prev_total_payments_stmt = select(
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.insurance_payment), 0) + 
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.patient_payment), 0)
        ).where(and_(*prev_conditions))
        prev_total_payments = float(await session.scalar(prev_total_payments_stmt) or 0.0)
        kpis.append(self._create_kpi("Total Payments", total_payments, prev_total_payments, "$"))

        # 3. Total Adjustments (insurance_adjustment + patient_adjustment)
        total_adjustments_stmt = select(
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.insurance_adjustment), 0) + 
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.patient_adjustment), 0)
        ).where(and_(*current_conditions))
        total_adjustments = float(await session.scalar(total_adjustments_stmt) or 0.0)
        
        prev_total_adjustments_stmt = select(
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.insurance_adjustment), 0) + 
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.patient_adjustment), 0)
        ).where(and_(*prev_conditions))
        prev_total_adjustments = float(await session.scalar(prev_total_adjustments_stmt) or 0.0)
        kpis.append(self._create_kpi("Total Adjustments", total_adjustments, prev_total_adjustments, "$"))

        # 4. Total AR Balance (total_balance)
        total_ar = await self._get_sum(session, ChargeAnalysisAcuronModel.total_balance, current_conditions) or 0.0
        prev_total_ar = await self._get_sum(session, ChargeAnalysisAcuronModel.total_balance, prev_conditions) or 0.0
        kpis.append(self._create_kpi("Total AR Balance", total_ar, prev_total_ar, "$"))

        # 5. Total Visits (from aprima_visit; model maps to aprima_visit)
        # Cast visitdate to date so comparison works when DB column is TEXT
        visitdate_as_date = cast(VisitExcellAcuronModel.visitdate, Date)
        visit_conditions = [
            visitdate_as_date >= start_date,
            visitdate_as_date <= end_date
        ]
        total_visits_stmt = select(func.count(VisitExcellAcuronModel.visitdate)).where(and_(*visit_conditions))
        total_visits = int(await session.scalar(total_visits_stmt) or 0)
        
        prev_visit_conditions = [
            visitdate_as_date >= prev_start_date,
            visitdate_as_date <= prev_end_date
        ]
        prev_total_visits_stmt = select(func.count(VisitExcellAcuronModel.visitdate)).where(and_(*prev_visit_conditions))
        prev_total_visits = int(await session.scalar(prev_total_visits_stmt) or 0)
        kpis.append(self._create_kpi("Total Visits", float(total_visits), float(prev_total_visits), ""))

        # 6. GCR (Gross Collection Rate) = payments / charges
        gcr = (total_payments / total_charges * 100) if total_charges > 0 else 0.0
        prev_gcr = (prev_total_payments / prev_total_charges * 100) if prev_total_charges > 0 else 0.0
        kpis.append(self._create_kpi("GCR", gcr, prev_gcr, "%"))

        # 7. 90+ AR % = (90+ open ageing AR / total open charges) * 100
        # Calculate AR older than 90 days: total_balance where service_date_start < 90 days ago
        ninety_days_ago = end_date - timedelta(days=90)
        ar_90_plus_conditions = current_conditions + [
            ChargeAnalysisAcuronModel.service_date_start < ninety_days_ago,
            ChargeAnalysisAcuronModel.total_balance > 0
        ]
        ar_90_plus = await self._get_sum(session, ChargeAnalysisAcuronModel.total_balance, ar_90_plus_conditions) or 0.0
        total_open_charges = total_charges  # Use total charges as open charges
        ar_90_percent = (ar_90_plus / total_open_charges * 100) if total_open_charges > 0 else 0.0
        
        prev_ninety_days_ago = prev_end_date - timedelta(days=90)
        prev_ar_90_plus_conditions = prev_conditions + [
            ChargeAnalysisAcuronModel.service_date_start < prev_ninety_days_ago,
            ChargeAnalysisAcuronModel.total_balance > 0
        ]
        prev_ar_90_plus = await self._get_sum(session, ChargeAnalysisAcuronModel.total_balance, prev_ar_90_plus_conditions) or 0.0
        prev_total_open_charges = prev_total_charges
        prev_ar_90_percent = (prev_ar_90_plus / prev_total_open_charges * 100) if prev_total_open_charges > 0 else 0.0
        kpis.append(self._create_kpi("90+ AR %", ar_90_percent, prev_ar_90_percent, "%"))

        # 8. Insurance Days in AR = Insurance open AR / Average charges of 90 days
        insurance_ar = await self._get_sum(
            session,
            ChargeAnalysisAcuronModel.insurance_balance,
            current_conditions
        ) or 0.0
        
        # Average charges of last 90 days (add 90d filter; don't assume current_conditions has 2 elements)
        ninety_days_ago = end_date - timedelta(days=90)
        avg_conditions = current_conditions + [
            ChargeAnalysisAcuronModel.service_date_start >= ninety_days_ago,
        ]
        avg_charges_90d = await self._get_sum(session, ChargeAnalysisAcuronModel.procedure_charge, avg_conditions) or 0.0
        avg_daily_charges = avg_charges_90d / 90 if avg_charges_90d > 0 else 0.0
        insurance_dar = (insurance_ar / avg_daily_charges) if avg_daily_charges > 0 else 0.0
        
        prev_insurance_ar = await self._get_sum(
            session,
            ChargeAnalysisAcuronModel.insurance_balance,
            prev_conditions
        ) or 0.0
        prev_ninety_days_ago = prev_end_date - timedelta(days=90)
        prev_avg_conditions = prev_conditions + [
            ChargeAnalysisAcuronModel.service_date_start >= prev_ninety_days_ago,
        ]
        prev_avg_charges_90d = await self._get_sum(session, ChargeAnalysisAcuronModel.procedure_charge, prev_avg_conditions) or 0.0
        prev_avg_daily_charges = prev_avg_charges_90d / 90 if prev_avg_charges_90d > 0 else 0.0
        prev_insurance_dar = (prev_insurance_ar / prev_avg_daily_charges) if prev_avg_daily_charges > 0 else 0.0
        
        kpis.append(self._create_kpi("Insurance Days in AR", insurance_dar, prev_insurance_dar, "Days"))

        # 9. Denial Rate = SUM(insurance_adjustment + patient_adjustment) * 100 / SUM(procedure_charge)
        # Provided formula: adjustments as percentage of total charges
        total_adjustments_stmt = select(
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.insurance_adjustment), 0) +
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.patient_adjustment), 0)
        ).where(and_(*current_conditions))
        total_adjustments = float(await session.scalar(total_adjustments_stmt) or 0.0)
        denial_rate = (total_adjustments / total_charges * 100) if total_charges > 0 else 0.0

        prev_total_adjustments_stmt = select(
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.insurance_adjustment), 0) +
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.patient_adjustment), 0)
        ).where(and_(*prev_conditions))
        prev_total_adjustments = float(await session.scalar(prev_total_adjustments_stmt) or 0.0)
        prev_denial_rate = (prev_total_adjustments / prev_total_charges * 100) if prev_total_charges > 0 else 0.0
        kpis.append(self._create_kpi("Denial Rate", denial_rate, prev_denial_rate, "%"))

        return kpis

    async def _get_sum(
        self, session: AsyncSession, column, conditions: list
    ) -> float:
        """Get sum of a column with conditions."""
        stmt = select(func.coalesce(func.sum(column), 0)).where(and_(*conditions))
        result = await session.scalar(stmt)
        return float(result or 0.0)

    async def _get_count(self, session: AsyncSession, conditions: list) -> int:
        """Get count with conditions."""
        stmt = select(func.count(ChargeAnalysisAcuronModel.superbill_id)).where(and_(*conditions))
        result = await session.scalar(stmt)
        return int(result or 0)

    def _empty_kpis_response(self, filters: AnalyticsOrganizationFilterDTO) -> KPIsResponseDTO:
        """Return empty KPIs when aprima_charge_analysis table/view is missing."""
        end_date = filters.end_date or date.today()
        start_date = filters.start_date or end_date
        name_unit = [
            ("Total Charges", "$"), ("Total Payments", "$"), ("Total Adjustments", "$"),
            ("Total AR Balance", "$"), ("Total Visits", None), ("GCR", "%"),
            ("90+ AR %", "%"), ("Insurance Days in AR", "Days"), ("Denial Rate", "%"),
        ]
        kpis = [
            KPIDTO(name=name, value=0.0, previous_value=None, change_percentage=None, unit=unit)
            for name, unit in name_unit
        ]
        return KPIsResponseDTO(
            kpis=kpis, period_start=start_date, period_end=end_date, current_unit="USD"
        )

    def _create_kpi(
        self, name: str, value: float, previous_value: float, unit: str
    ) -> KPIDTO:
        """Create a KPI DTO with change percentage."""
        change_percentage = (
            ((value - previous_value) / previous_value * 100) if previous_value != 0 else 0.0
        )
        return KPIDTO(
            name=name,
            value=round(value, 2),
            previous_value=round(previous_value, 2) if previous_value else None,
            change_percentage=round(change_percentage, 2) if previous_value else None,
            unit=unit,
        )

    async def _get_patient_recall_metrics(
        self, session: AsyncSession, start_date: date, end_date: date
    ) -> dict:
        """Get patient recall metrics from aprima_patient using actual columns: personuid, provideruid, lastmodifieddate."""
        try:
            stmt = text("""
                SELECT 
                    COUNT(DISTINCT personuid) as total_recalls,
                    COUNT(DISTINCT provideruid) as providers_with_recalls,
                    COUNT(*) as total_recall_appointments
                FROM aprima_patient
                WHERE lastmodifieddate IS NOT NULL
                AND lastmodifieddate::date >= :start_date
                AND lastmodifieddate::date <= :end_date
            """)
            result = await session.execute(stmt, {"start_date": start_date, "end_date": end_date})
            row = result.first()
            if row:
                return {
                    "total_recalls": row.total_recalls or 0,
                    "providers_with_recalls": row.providers_with_recalls or 0,
                    "total_recall_appointments": row.total_recall_appointments or 0,
                }
            return {"total_recalls": 0, "providers_with_recalls": 0, "total_recall_appointments": 0}
        except Exception as e:
            self._logger.warning(f"Could not fetch patient recall metrics: {str(e)}")
            return {"total_recalls": 0, "providers_with_recalls": 0, "total_recall_appointments": 0}
