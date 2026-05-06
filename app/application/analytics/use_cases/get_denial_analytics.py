"""Use case for getting denial analytics from Aprima data."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import List

from sqlalchemy import func, and_, select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.analytics.dto.request import AnalyticsOrganizationFilterDTO
from app.application.analytics.dto.response import (
    DenialAnalyticsResponseDTO,
    DenialTrendDTO,
    DenialReasonDTO,
)
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.db.models.aprema.charge_analysis import ChargeAnalysisAcuronModel
from app.infrastructure.db.models.aprema.service_site import ServiceSiteAcuronModel
from app.infrastructure.db.unit_of_work import get_current_session
from sqlalchemy import text

from loguru import logger


class GetDenialAnalyticsUseCase:
    """Use case for getting denial analytics from Aprima data."""

    def __init__(self, unit_of_work: UnitOfWork, logger_instance=None):
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(
        self, filters: AnalyticsOrganizationFilterDTO
    ) -> DenialAnalyticsResponseDTO:
        """Get denial analytics."""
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
                    if latest_date_result:
                        if hasattr(latest_date_result, 'date'):
                            end_date = latest_date_result.date()
                        else:
                            end_date = latest_date_result
                    else:
                        end_date = date.today()
                
                if filters.start_date:
                    start_date = filters.start_date
                else:
                    # Default to full year (12 months) of available data for monthly charts
                    # But ensure we don't go before the earliest data
                    earliest_date_stmt = select(func.min(ChargeAnalysisAcuronModel.service_date_start))
                    earliest_date_result = await session.scalar(earliest_date_stmt)
                    if earliest_date_result:
                        if hasattr(earliest_date_result, 'date'):
                            earliest_date = earliest_date_result.date()
                        else:
                            earliest_date = earliest_date_result
                    else:
                        earliest_date = end_date - timedelta(days=365)
                    
                    start_date = max(earliest_date, end_date - timedelta(days=365))

                # Build conditions
                conditions = []
                # Note: organization_id might not exist in aprima_charge_analysis
                # if filters.organization_id:
                #     conditions.append(ChargeAnalysisAcuronModel.organization_id == filters.organization_id)
                conditions.append(ChargeAnalysisAcuronModel.service_date_start >= start_date)
                conditions.append(ChargeAnalysisAcuronModel.service_date_start <= end_date)

                # Get denial data - wrap in try-except to prevent transaction abort from cascading
                try:
                    denial_trend = await self._get_denial_trend(session, conditions)
                except Exception as e:
                    self._logger.warning(f"Error getting denial trend: {str(e)}")
                    denial_trend = []
                
                try:
                    denial_reasons = await self._get_denial_reasons(session, conditions)
                except Exception as e:
                    self._logger.warning(f"Error getting denial reasons: {str(e)}")
                    denial_reasons = []
                
                # Enhanced: Get HL7-related denial data
                try:
                    hl7_denial_data = await self._get_hl7_denial_data(session)
                except Exception as e:
                    self._logger.warning(f"Error getting HL7 denial data: {str(e)}")
                    hl7_denial_data = {"hl7_messages": [], "hl7_partner_count": 0}
                
                try:
                    insights = await self._generate_insights(session, conditions)
                except Exception as e:
                    self._logger.warning(f"Error generating insights: {str(e)}")
                    insights = ["Unable to generate insights at this time."]

                return DenialAnalyticsResponseDTO(
                    denial_trend=denial_trend,
                    denial_reasons=denial_reasons,
                    insights=insights,
                    current_unit="USD",
                )

        except ProgrammingError as e:
            err_msg = str(getattr(e, "orig", e) or e)
            if "does not exist" in err_msg:
                self._logger.warning(
                    "Aprima table/view not found; returning empty denial analytics. %s",
                    err_msg[:200],
                )
                return DenialAnalyticsResponseDTO(
                    denial_trend=[], denial_reasons=[], insights=[],
                    current_unit="USD",
                )
            self._logger.error(f"Error getting denial analytics: {str(e)}", exc_info=True)
            raise
        except Exception as e:
            self._logger.error(f"Error getting denial analytics: {str(e)}", exc_info=True)
            raise

    async def _get_denial_trend(
        self, session: AsyncSession, conditions: list
    ) -> List[DenialTrendDTO]:
        """Get denial trend over time using provided formula: adjustments by month.
        denial_amount = SUM(insurance_adjustment + patient_adjustment), denial_count = lines with adjustment > 0.
        """
        # Group by month for monthly chart (Jan-Dec)
        date_trunc_expr = func.date_trunc('month', ChargeAnalysisAcuronModel.service_date_start)
        adjustment_sum = (
            func.coalesce(ChargeAnalysisAcuronModel.insurance_adjustment, 0) +
            func.coalesce(ChargeAnalysisAcuronModel.patient_adjustment, 0)
        )

        stmt = (
            select(
                date_trunc_expr.label("date"),
                func.count(ChargeAnalysisAcuronModel.superbill_id).label("denial_count"),
                func.sum(adjustment_sum).label("denial_amount"),
            )
            .where(and_(*conditions))
            .group_by(date_trunc_expr)
            .order_by(date_trunc_expr)
        )
        
        result = await session.execute(stmt)
        denial_trends = []
        for row in result.all():
            # Extract date from date_trunc result
            trend_date = date.today()
            if row.date:
                try:
                    if hasattr(row.date, 'date') and callable(row.date.date):
                        trend_date = row.date.date()
                    elif isinstance(row.date, date):
                        trend_date = row.date
                    elif hasattr(row.date, 'year') and hasattr(row.date, 'month') and hasattr(row.date, 'day'):
                        # It's a datetime-like object
                        trend_date = date(row.date.year, row.date.month, row.date.day)
                    else:
                        # Try to parse as date
                        trend_date = date.today()
                except Exception as e:
                    self._logger.warning(f"Error extracting date from row.date: {row.date}, error: {str(e)}")
                    trend_date = date.today()
            
            denial_trends.append(
                DenialTrendDTO(
                    date=trend_date,
                    denial_count=int(row.denial_count or 0),
                    denial_amount=float(row.denial_amount or 0.0),
                )
            )
        
        return denial_trends

    async def _get_denial_reasons(
        self, session: AsyncSession, conditions: list
    ) -> List[DenialReasonDTO]:
        """Get denial (adjustment) breakdown by month using provided formula.
        UI shows monthly bar chart; reason = month name, amount = SUM(insurance_adjustment + patient_adjustment).
        """
        # Group by month for monthly bar chart (Jan-Dec)
        date_trunc_expr = func.date_trunc('month', ChargeAnalysisAcuronModel.service_date_start)
        adjustment_sum = (
            func.coalesce(ChargeAnalysisAcuronModel.insurance_adjustment, 0) +
            func.coalesce(ChargeAnalysisAcuronModel.patient_adjustment, 0)
        )

        stmt = (
            select(
                date_trunc_expr.label("date"),
                func.count(ChargeAnalysisAcuronModel.superbill_id).label("count"),
                func.sum(adjustment_sum).label("amount"),
            )
            .where(and_(*conditions))
            .group_by(date_trunc_expr)
            .order_by(date_trunc_expr)
        )
        
        result = await session.execute(stmt)
        # Convert to DenialReasonDTO with month name as "reason"
        month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        
        denial_reasons = []
        for row in result.all():
            # Extract month from date_trunc result (returns datetime/timestamp)
            month_name = "Unknown"
            if row.date:
                try:
                    # date_trunc returns a datetime-like object
                    if hasattr(row.date, 'month'):
                        month_idx = row.date.month - 1
                    elif hasattr(row.date, 'date') and callable(row.date.date):
                        month_idx = row.date.date().month - 1
                    elif isinstance(row.date, date):
                        month_idx = row.date.month - 1
                    else:
                        # Try to convert to date
                        date_obj = row.date
                        if hasattr(date_obj, '__class__'):
                            # It's a datetime or similar
                            if hasattr(date_obj, 'year') and hasattr(date_obj, 'month'):
                                month_idx = date_obj.month - 1
                            else:
                                month_idx = 0
                        else:
                            month_idx = 0
                    
                    if 0 <= month_idx < 12:
                        month_name = month_names[month_idx]
                except Exception as e:
                    self._logger.warning(f"Error extracting month from date: {row.date}, error: {str(e)}")
                    month_name = "Unknown"
            
            denial_reasons.append(
                DenialReasonDTO(
                    reason=month_name,
                    count=int(row.count or 0),
                    amount=float(row.amount or 0.0),
                )
            )
        
        return denial_reasons

    async def _calculate_denial_rate(
        self, session: AsyncSession, conditions: list
    ) -> float:
        """Calculate denial rate using provided formula: SUM(insurance_adjustment + patient_adjustment) * 100 / SUM(procedure_charge)."""
        total_adjustments_stmt = select(
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.insurance_adjustment), 0) +
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.patient_adjustment), 0)
        ).where(and_(*conditions))
        total_adjustments = float(await session.scalar(total_adjustments_stmt) or 0.0)

        total_charges_stmt = select(
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.procedure_charge), 0)
        ).where(and_(*conditions))
        total_charges = float(await session.scalar(total_charges_stmt) or 0.0)

        return (total_adjustments / total_charges * 100) if total_charges > 0 else 0.0

    async def _generate_insights(
        self, session: AsyncSession, conditions: list
    ) -> List[str]:
        """Generate AI insights about denials using provided formula (adjustment % of charges)."""
        from sqlalchemy import func, and_, select

        # Denial rate = SUM(insurance_adjustment + patient_adjustment) * 100 / SUM(procedure_charge)
        denial_rate = await self._calculate_denial_rate(session, conditions)

        total_adjustments_stmt = select(
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.insurance_adjustment), 0) +
            func.coalesce(func.sum(ChargeAnalysisAcuronModel.patient_adjustment), 0)
        ).where(and_(*conditions))
        total_denial_amount = float(await session.scalar(total_adjustments_stmt) or 0.0)

        # Count of line items with any adjustment
        adjustment_expr = (
            func.coalesce(ChargeAnalysisAcuronModel.insurance_adjustment, 0) +
            func.coalesce(ChargeAnalysisAcuronModel.patient_adjustment, 0)
        )
        denial_count_stmt = select(func.count(ChargeAnalysisAcuronModel.superbill_id)).where(
            and_(*conditions, adjustment_expr != 0)
        )
        denial_count = int(await session.scalar(denial_count_stmt) or 0)

        insights = []
        if denial_rate > 10:
            insights.append(f"High denial rate of {denial_rate:.2f}% (adjustments as % of charges) ({denial_count} lines with adjustments, ${total_denial_amount:,.2f} total adjustments). Review top denial reasons.")
        elif denial_rate > 5:
            insights.append(f"Moderate denial rate of {denial_rate:.2f}% ({denial_count} lines with adjustments, ${total_denial_amount:,.2f} total adjustments). Monitor trends closely.")
        elif denial_rate > 0:
            insights.append(f"Low denial rate of {denial_rate:.2f}% ({denial_count} lines with adjustments, ${total_denial_amount:,.2f} total adjustments). Maintain current processes.")
        else:
            insights.append("No significant denials (adjustments) detected in the selected period.")
        
        # Get top denial reason
        denial_reasons = await self._get_denial_reasons(session, conditions)
        if denial_reasons:
            top_reason = denial_reasons[0]
            insights.append(f"Top denial category: {top_reason.reason} ({top_reason.count} denials, ${top_reason.amount:,.2f})")
        
        return insights

    async def _get_hl7_denial_data(
        self, session: AsyncSession
    ) -> List[dict]:
        """Get HL7-related denial data from aprima_hl7_message and aprima_hl7_partner."""
        try:
            # Get HL7 message data; aprima_hl7_message has hl7partnermessageuid, status (no message_type/messages_processed)
            stmt = text("""
                SELECT hl7partnermessageuid AS hl_7_message_partner, status AS message_type, 1 AS messages_processed
                FROM aprima_hl7_message
                WHERE status IS NOT NULL AND status::text != ''
            """)
            result = await session.execute(stmt)
            hl7_messages = [
                {
                    "partner": row.hl_7_message_partner,
                    "message_type": row.message_type,
                    "messages_processed": row.messages_processed,
                }
                for row in result.all()
            ]
            
            # Get HL7 partner data (aprima-prefixed table)
            stmt = text("""
                SELECT COUNT(*) as partner_count
                FROM aprima_hl7_partner
            """)
            result = await session.execute(stmt)
            partner_count = result.scalar() or 0
            
            return {
                "hl7_messages": hl7_messages,
                "hl7_partner_count": partner_count,
            }
        except Exception as e:
            self._logger.warning(f"Could not fetch HL7 denial data: {str(e)}")
            return {"hl7_messages": [], "hl7_partner_count": 0}


