"""Use case for getting financial summarization from Aprima data."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import List, Dict, Any

from sqlalchemy import func, and_, select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.analytics.dto.request import AnalyticsOrganizationFilterDTO
from app.application.analytics.dto.response import (
    FinancialSummarizationResponseDTO,
    TimeSeriesDataPointDTO,
    PayerDataPointDTO,
)
from app.application.analytics.services.site_resolution import resolve_service_site_names
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.db.models.aprema.charge_analysis import ChargeAnalysisAcuronModel
from app.infrastructure.db.models.aprema.service_site import ServiceSiteAcuronModel
from app.infrastructure.db.models.aprema.appointment_report import AppointmentReportAcuronModel
from app.infrastructure.db.models.aprema.acuron_report import AcuronReportModel
from app.infrastructure.db.unit_of_work import get_current_session
from sqlalchemy import text

from loguru import logger


class GetFinancialSummarizationUseCase:
    """Use case for getting financial summarization from Aprima data."""

    def __init__(self, unit_of_work: UnitOfWork, logger_instance=None):
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(
        self, filters: AnalyticsOrganizationFilterDTO
    ) -> FinancialSummarizationResponseDTO:
        """Get financial summarization."""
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

                # Get financial data
                charges = await self._get_charges_over_time(session, conditions)
                payments = await self._get_payments_over_time(session, conditions)
                adjustments = await self._get_adjustments_over_time(session, conditions)
                ar_balance_trend = await self._get_ar_balance_trend(session, conditions)
                net_revenue = await self._get_net_revenue(session, conditions)
                payments_by_payer = await self._get_payments_by_payer(session, conditions)
                charges_by_payer = await self._get_charges_by_payer(session, conditions)
                collection_rate_by_payer = await self._get_collection_rate_by_payer(session, conditions)
                # Enhanced: Add service site breakdown for location-based analytics
                charges_by_service_site = await self._get_charges_by_service_site(session, conditions)
                payments_by_service_site = await self._get_payments_by_service_site(session, conditions)
                # Resolve service site UIDs to names via aprima_list_service_site when available
                site_uids = list({
                    p.payer for p in charges_by_service_site + payments_by_service_site
                    if p.payer and p.payer != "Unknown"
                })
                site_name_map = await resolve_service_site_names(session, site_uids) if site_uids else {}
                def _site_label(s: str) -> str:
                    return site_name_map.get(s, s) if s else "Unknown"
                charges_by_service_site = [
                    PayerDataPointDTO(payer=_site_label(p.payer), value=p.value) for p in charges_by_service_site
                ]
                payments_by_service_site = [
                    PayerDataPointDTO(payer=_site_label(p.payer), value=p.value) for p in payments_by_service_site
                ]
                # Enhanced: Get report metadata from aprima_report_lists
                report_metadata = await self._get_report_metadata(session)
                insights = await self._generate_insights(session, conditions)

                return FinancialSummarizationResponseDTO(
                    charges=charges,
                    payments=payments,
                    adjustments=adjustments,
                    ar_balance_trend=ar_balance_trend,
                    net_revenue=net_revenue,
                    payments_by_payer=payments_by_payer,
                    charges_by_payer=charges_by_payer,
                    collection_rate_by_payer=collection_rate_by_payer,
                    charges_by_service_site=charges_by_service_site,
                    payments_by_service_site=payments_by_service_site,
                    insights=insights,
                    current_unit="USD",
                )

        except ProgrammingError as e:
            err_msg = str(getattr(e, "orig", e) or e)
            if "does not exist" in err_msg:
                self._logger.warning(
                    "Aprima table/view not found; returning empty financial summarization. %s",
                    err_msg[:200],
                )
                return FinancialSummarizationResponseDTO(
                    charges=[], payments=[], adjustments=[], ar_balance_trend=[],
                    net_revenue=[], payments_by_payer=[], charges_by_payer=[],
                    collection_rate_by_payer=[], charges_by_service_site=[],
                    payments_by_service_site=[], insights=[],
                    current_unit="USD",
                )
            self._logger.error(f"Error getting financial summarization: {str(e)}", exc_info=True)
            raise
        except Exception as e:
            self._logger.error(f"Error getting financial summarization: {str(e)}", exc_info=True)
            raise

    async def _get_charges_over_time(
        self, session: AsyncSession, conditions: list
    ) -> List[TimeSeriesDataPointDTO]:
        """Get charges over time."""
        stmt = (
            select(
                func.date(ChargeAnalysisAcuronModel.service_date_start).label("date"),
                func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0)).label("value"),
            )
            .where(and_(*conditions))
            .group_by(func.date(ChargeAnalysisAcuronModel.service_date_start))
            .order_by(func.date(ChargeAnalysisAcuronModel.service_date_start))
        )
        
        result = await session.execute(stmt)
        return [
            TimeSeriesDataPointDTO(
                date=row.date,
                value=float(row.value or 0.0),
            )
            for row in result.all()
        ]

    async def _get_report_metadata(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get report metadata from aprima_report_lists."""
        try:
            stmt = select(
                AcuronReportModel.category,
                AcuronReportModel.report_name,
                AcuronReportModel.tablename,
                AcuronReportModel.status,
            )
            result = await session.execute(stmt)
            return [
                {
                    "category": row.category,
                    "report_name": row.report_name,
                    "tablename": row.tablename,
                    "status": row.status,
                }
                for row in result.all()
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch report metadata: {str(e)}")
            return []

    async def _get_payments_over_time(
        self, session: AsyncSession, conditions: list
    ) -> List[TimeSeriesDataPointDTO]:
        """Get payments over time.
        
        Note: Using service_date_start for better alignment with charges,
        but can also use posting_date if needed for payment posting trends.
        """
        stmt = (
            select(
                func.date(ChargeAnalysisAcuronModel.service_date_start).label("date"),
                func.sum(
                    func.coalesce(ChargeAnalysisAcuronModel.insurance_payment, 0) + 
                    func.coalesce(ChargeAnalysisAcuronModel.patient_payment, 0)
                ).label("value"),
            )
            .where(and_(*conditions))
            .group_by(func.date(ChargeAnalysisAcuronModel.service_date_start))
            .order_by(func.date(ChargeAnalysisAcuronModel.service_date_start))
        )
        
        result = await session.execute(stmt)
        return [
            TimeSeriesDataPointDTO(
                date=row.date,
                value=float(row.value or 0.0),
            )
            for row in result.all()
        ]

    async def _get_report_metadata(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get report metadata from aprima_report_lists."""
        try:
            stmt = select(
                AcuronReportModel.category,
                AcuronReportModel.report_name,
                AcuronReportModel.tablename,
                AcuronReportModel.status,
            )
            result = await session.execute(stmt)
            return [
                {
                    "category": row.category,
                    "report_name": row.report_name,
                    "tablename": row.tablename,
                    "status": row.status,
                }
                for row in result.all()
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch report metadata: {str(e)}")
            return []

    async def _get_adjustments_over_time(
        self, session: AsyncSession, conditions: list
    ) -> List[TimeSeriesDataPointDTO]:
        """Get adjustments over time."""
        stmt = (
            select(
                func.date(ChargeAnalysisAcuronModel.service_date_start).label("date"),
                func.sum(
                    func.coalesce(ChargeAnalysisAcuronModel.insurance_adjustment, 0) + 
                    func.coalesce(ChargeAnalysisAcuronModel.patient_adjustment, 0)
                ).label("value"),
            )
            .where(and_(*conditions))
            .group_by(func.date(ChargeAnalysisAcuronModel.service_date_start))
            .order_by(func.date(ChargeAnalysisAcuronModel.service_date_start))
        )
        
        result = await session.execute(stmt)
        return [
            TimeSeriesDataPointDTO(
                date=row.date,
                value=float(row.value or 0.0),
            )
            for row in result.all()
        ]

    async def _get_report_metadata(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get report metadata from aprima_report_lists."""
        try:
            stmt = select(
                AcuronReportModel.category,
                AcuronReportModel.report_name,
                AcuronReportModel.tablename,
                AcuronReportModel.status,
            )
            result = await session.execute(stmt)
            return [
                {
                    "category": row.category,
                    "report_name": row.report_name,
                    "tablename": row.tablename,
                    "status": row.status,
                }
                for row in result.all()
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch report metadata: {str(e)}")
            return []

    async def _get_payments_by_payer(
        self, session: AsyncSession, conditions: list
    ) -> List[PayerDataPointDTO]:
        """Get payments grouped by payer."""
        stmt = (
            select(
                ChargeAnalysisAcuronModel.payer_name,
                func.sum(
                    func.coalesce(ChargeAnalysisAcuronModel.insurance_payment, 0) + 
                    func.coalesce(ChargeAnalysisAcuronModel.patient_payment, 0)
                ).label("value"),
            )
            .where(and_(*conditions))
            .group_by(ChargeAnalysisAcuronModel.payer_name)
            .order_by(func.sum(
                func.coalesce(ChargeAnalysisAcuronModel.insurance_payment, 0) + 
                func.coalesce(ChargeAnalysisAcuronModel.patient_payment, 0)
            ).desc())
        )
        
        result = await session.execute(stmt)
        return [
            PayerDataPointDTO(
                payer=row.payer_name or "Unknown",
                value=float(row.value or 0.0),
            )
            for row in result.all()
        ]

    async def _get_report_metadata(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get report metadata from aprima_report_lists."""
        try:
            stmt = select(
                AcuronReportModel.category,
                AcuronReportModel.report_name,
                AcuronReportModel.tablename,
                AcuronReportModel.status,
            )
            result = await session.execute(stmt)
            return [
                {
                    "category": row.category,
                    "report_name": row.report_name,
                    "tablename": row.tablename,
                    "status": row.status,
                }
                for row in result.all()
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch report metadata: {str(e)}")
            return []

    async def _get_charges_by_payer(
        self, session: AsyncSession, conditions: list
    ) -> List[PayerDataPointDTO]:
        """Get charges grouped by payer."""
        stmt = (
            select(
                ChargeAnalysisAcuronModel.payer_name,
                func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0)).label("value"),
            )
            .where(and_(*conditions))
            .group_by(ChargeAnalysisAcuronModel.payer_name)
            .order_by(func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0)).desc())
        )
        
        result = await session.execute(stmt)
        return [
            PayerDataPointDTO(
                payer=row.payer_name or "Unknown",
                value=float(row.value or 0.0),
            )
            for row in result.all()
        ]

    async def _get_report_metadata(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get report metadata from aprima_report_lists."""
        try:
            stmt = select(
                AcuronReportModel.category,
                AcuronReportModel.report_name,
                AcuronReportModel.tablename,
                AcuronReportModel.status,
            )
            result = await session.execute(stmt)
            return [
                {
                    "category": row.category,
                    "report_name": row.report_name,
                    "tablename": row.tablename,
                    "status": row.status,
                }
                for row in result.all()
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch report metadata: {str(e)}")
            return []

    async def _get_ar_balance_trend(
        self, session: AsyncSession, conditions: list
    ) -> List[TimeSeriesDataPointDTO]:
        """Get AR balance trend over time."""
        stmt = (
            select(
                func.date(ChargeAnalysisAcuronModel.service_date_start).label("date"),
                func.sum(func.coalesce(ChargeAnalysisAcuronModel.total_balance, 0)).label("value"),
            )
            .where(and_(*conditions))
            .group_by(func.date(ChargeAnalysisAcuronModel.service_date_start))
            .order_by(func.date(ChargeAnalysisAcuronModel.service_date_start))
        )
        
        result = await session.execute(stmt)
        return [
            TimeSeriesDataPointDTO(
                date=row.date,
                value=float(row.value or 0.0),
            )
            for row in result.all()
        ]

    async def _get_report_metadata(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get report metadata from aprima_report_lists."""
        try:
            stmt = select(
                AcuronReportModel.category,
                AcuronReportModel.report_name,
                AcuronReportModel.tablename,
                AcuronReportModel.status,
            )
            result = await session.execute(stmt)
            return [
                {
                    "category": row.category,
                    "report_name": row.report_name,
                    "tablename": row.tablename,
                    "status": row.status,
                }
                for row in result.all()
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch report metadata: {str(e)}")
            return []

    async def _get_net_revenue(
        self, session: AsyncSession, conditions: list
    ) -> List[TimeSeriesDataPointDTO]:
        """Get net revenue (charges - adjustments) over time."""
        stmt = (
            select(
                func.date(ChargeAnalysisAcuronModel.service_date_start).label("date"),
                (
                    func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0)) -
                    func.sum(
                        func.coalesce(ChargeAnalysisAcuronModel.insurance_adjustment, 0) + 
                        func.coalesce(ChargeAnalysisAcuronModel.patient_adjustment, 0)
                    )
                ).label("value"),
            )
            .where(and_(*conditions))
            .group_by(func.date(ChargeAnalysisAcuronModel.service_date_start))
            .order_by(func.date(ChargeAnalysisAcuronModel.service_date_start))
        )
        
        result = await session.execute(stmt)
        return [
            TimeSeriesDataPointDTO(
                date=row.date,
                value=float(row.value or 0.0),
            )
            for row in result.all()
        ]

    async def _get_report_metadata(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get report metadata from aprima_report_lists."""
        try:
            stmt = select(
                AcuronReportModel.category,
                AcuronReportModel.report_name,
                AcuronReportModel.tablename,
                AcuronReportModel.status,
            )
            result = await session.execute(stmt)
            return [
                {
                    "category": row.category,
                    "report_name": row.report_name,
                    "tablename": row.tablename,
                    "status": row.status,
                }
                for row in result.all()
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch report metadata: {str(e)}")
            return []

    async def _get_collection_rate_by_payer(
        self, session: AsyncSession, conditions: list
    ) -> List[PayerDataPointDTO]:
        """Get collection rate (payments/charges * 100) by payer."""
        stmt = (
            select(
                ChargeAnalysisAcuronModel.payer_name,
                func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0)).label("total_charges"),
                func.sum(
                    func.coalesce(ChargeAnalysisAcuronModel.insurance_payment, 0) + 
                    func.coalesce(ChargeAnalysisAcuronModel.patient_payment, 0)
                ).label("total_payments"),
            )
            .where(and_(*conditions))
            .group_by(ChargeAnalysisAcuronModel.payer_name)
            .having(func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0)) > 0)
        )
        
        result = await session.execute(stmt)
        return [
            PayerDataPointDTO(
                payer=row.payer_name or "Unknown",
                value=float(
                    (float(row.total_payments) / float(row.total_charges) * 100) if float(row.total_charges or 0) > 0 else 0.0
                ),
            )
            for row in result.all()
        ]

    async def _get_report_metadata(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get report metadata from aprima_report_lists."""
        try:
            stmt = select(
                AcuronReportModel.category,
                AcuronReportModel.report_name,
                AcuronReportModel.tablename,
                AcuronReportModel.status,
            )
            result = await session.execute(stmt)
            return [
                {
                    "category": row.category,
                    "report_name": row.report_name,
                    "tablename": row.tablename,
                    "status": row.status,
                }
                for row in result.all()
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch report metadata: {str(e)}")
            return []

    async def _generate_insights(
        self, session: AsyncSession, conditions: list
    ) -> List[str]:
        """Generate AI insights about financial data."""
        from sqlalchemy import func, and_, select
        total_charges_stmt = select(func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0))).where(and_(*conditions))
        total_charges = float(await session.scalar(total_charges_stmt) or 0.0)
        
        total_payments_stmt = select(
            func.sum(func.coalesce(ChargeAnalysisAcuronModel.insurance_payment, 0) + 
                    func.coalesce(ChargeAnalysisAcuronModel.patient_payment, 0))
        ).where(and_(*conditions))
        total_payments = float(await session.scalar(total_payments_stmt) or 0.0)
        
        total_adjustments_stmt = select(
            func.sum(func.coalesce(ChargeAnalysisAcuronModel.insurance_adjustment, 0) + 
                    func.coalesce(ChargeAnalysisAcuronModel.patient_adjustment, 0))
        ).where(and_(*conditions))
        total_adjustments = float(await session.scalar(total_adjustments_stmt) or 0.0)
        
        total_ar_stmt = select(func.sum(func.coalesce(ChargeAnalysisAcuronModel.total_balance, 0))).where(and_(*conditions))
        total_ar = float(await session.scalar(total_ar_stmt) or 0.0)
        
        net_revenue = total_charges - total_adjustments
        gcr = (total_payments / total_charges * 100) if total_charges > 0 else 0.0
        adjustment_rate = (total_adjustments / total_charges * 100) if total_charges > 0 else 0.0
        ar_to_charges_ratio = (total_ar / total_charges * 100) if total_charges > 0 else 0.0
        
        insights = []
        if gcr > 80:
            insights.append(f"Excellent GCR of {gcr:.2f}%. Maintain current collection processes.")
        elif gcr > 60:
            insights.append(f"Good GCR of {gcr:.2f}%. Consider optimizing collection processes.")
        else:
            insights.append(f"Low GCR of {gcr:.2f}%. Review collection strategies.")
        
        if adjustment_rate > 10:
            insights.append(f"High adjustment rate of {adjustment_rate:.2f}%. Review contract terms and coding.")
        else:
            insights.append(f"Adjustment rate of {adjustment_rate:.2f}% is within normal range.")
        
        if net_revenue > 0:
            insights.append(f"Net revenue of ${net_revenue:,.2f} after ${total_adjustments:,.2f} in adjustments.")
        
        if ar_to_charges_ratio > 20:
            insights.append(f"AR balance represents {ar_to_charges_ratio:.2f}% of charges. Monitor collection efforts.")
        elif total_ar > 0:
            insights.append(f"AR balance of ${total_ar:,.2f} requires attention.")
        
        return insights

    async def _get_charges_by_service_site(
        self, session: AsyncSession, conditions: list
    ) -> List[PayerDataPointDTO]:
        """Get charges grouped by service site."""
        stmt = (
            select(
                ChargeAnalysisAcuronModel.service_site,
                func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0)).label("total_charges"),
            )
            .where(and_(*conditions))
            .where(ChargeAnalysisAcuronModel.service_site.isnot(None))
            .group_by(ChargeAnalysisAcuronModel.service_site)
            .order_by(func.sum(func.coalesce(ChargeAnalysisAcuronModel.procedure_charge, 0)).desc())
        )
        
        result = await session.execute(stmt)
        return [
            PayerDataPointDTO(
                payer=row.service_site or "Unknown",
                value=float(row.total_charges or 0),
            )
            for row in result.all()
        ]

    async def _get_report_metadata(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get report metadata from aprima_report_lists."""
        try:
            stmt = select(
                AcuronReportModel.category,
                AcuronReportModel.report_name,
                AcuronReportModel.tablename,
                AcuronReportModel.status,
            )
            result = await session.execute(stmt)
            return [
                {
                    "category": row.category,
                    "report_name": row.report_name,
                    "tablename": row.tablename,
                    "status": row.status,
                }
                for row in result.all()
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch report metadata: {str(e)}")
            return []

    async def _get_payments_by_service_site(
        self, session: AsyncSession, conditions: list
    ) -> List[PayerDataPointDTO]:
        """Get payments grouped by service site."""
        stmt = (
            select(
                ChargeAnalysisAcuronModel.service_site,
                func.sum(
                    func.coalesce(ChargeAnalysisAcuronModel.insurance_payment, 0) + 
                    func.coalesce(ChargeAnalysisAcuronModel.patient_payment, 0)
                ).label("total_payments"),
            )
            .where(and_(*conditions))
            .where(ChargeAnalysisAcuronModel.service_site.isnot(None))
            .group_by(ChargeAnalysisAcuronModel.service_site)
            .order_by(func.sum(
                func.coalesce(ChargeAnalysisAcuronModel.insurance_payment, 0) + 
                func.coalesce(ChargeAnalysisAcuronModel.patient_payment, 0)
            ).desc())
        )
        
        result = await session.execute(stmt)
        return [
            PayerDataPointDTO(
                payer=row.service_site or "Unknown",
                value=float(row.total_payments or 0),
            )
            for row in result.all()
        ]

    async def _get_report_metadata(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get report metadata from aprima_report_lists."""
        try:
            stmt = select(
                AcuronReportModel.category,
                AcuronReportModel.report_name,
                AcuronReportModel.tablename,
                AcuronReportModel.status,
            )
            result = await session.execute(stmt)
            return [
                {
                    "category": row.category,
                    "report_name": row.report_name,
                    "tablename": row.tablename,
                    "status": row.status,
                }
                for row in result.all()
            ]
        except Exception as e:
            self._logger.warning(f"Could not fetch report metadata: {str(e)}")
            return []


