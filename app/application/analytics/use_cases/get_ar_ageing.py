"""Use case for getting AR ageing from Aprima data."""

from __future__ import annotations

from datetime import date
from typing import List

from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.analytics.dto.request import AnalyticsOrganizationFilterDTO
from app.application.analytics.dto.response import (
    ARAgeingBucketDTO,
    ARAgeingResponseDTO,
)
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.db.unit_of_work import get_current_session

from loguru import logger

# AR ageing bucket ranges: 0-30, 31-60, 61-90, 91-120, 121-180, 181-365, 365+
AR_AGEING_BUCKETS = [
    (0, 30, "0-30"),
    (31, 60, "31-60"),
    (61, 90, "61-90"),
    (91, 120, "91-120"),
    (121, 180, "121-180"),
    (181, 365, "181-365"),
    (366, None, "365+"),  # None = open-ended
]


class GetARAgeingUseCase:
    """Use case for getting AR ageing from Aprima data."""

    def __init__(self, unit_of_work: UnitOfWork, logger_instance=None):
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(
        self, filters: AnalyticsOrganizationFilterDTO
    ) -> ARAgeingResponseDTO:
        """Get AR ageing data by range (0-30, 31-60, ..., 365+). Insurance and patient amounts in each bucket; overall data from month start of earliest data through today. Filters (month/year/days) are not applied."""
        try:
            async with self._unit_of_work:
                session = get_current_session()
                if not session:
                    raise RuntimeError("No active database session")
                ageing_buckets = await self._get_ageing_by_buckets(session, date.today())
                return ARAgeingResponseDTO(
                    ageing_buckets=ageing_buckets,
                    current_unit="USD",
                )
        except ProgrammingError as e:
            err_msg = str(getattr(e, "orig", e) or e)
            if "does not exist" in err_msg:
                self._logger.warning(
                    "Aprima table/view not found; returning empty AR ageing. %s",
                    err_msg[:200],
                )
                return ARAgeingResponseDTO(
                    ageing_buckets=[],
                    current_unit="USD",
                )
            self._logger.error(f"Error getting AR ageing: {str(e)}", exc_info=True)
            raise
        except Exception as e:
            self._logger.error(f"Error getting AR ageing: {str(e)}", exc_info=True)
            raise

    async def _get_ageing_by_buckets(
        self, session: AsyncSession, as_of_date: date
    ) -> List[ARAgeingBucketDTO]:
        """Get AR amounts by age bucket (0-30, 31-60, ..., 365+) as of as_of_date.
        Uses overall data: from the start of the month of the earliest service_date through as_of_date.
        Open AR: uses total_balance when > 0; otherwise computes from (charge - payments - adjustments)
        so ageing works when balance columns are not populated (e.g. view sets them to 0).
        """
        # When balance columns are 0/NULL (common in views), compute AR: charge - payments - adjustments
        stmt = text("""
            WITH range AS (
                SELECT COALESCE(DATE_TRUNC('month', MIN(service_date_start))::date, CAST(:as_of AS date)) AS start_from
                FROM aprima_charge_analysis
                WHERE service_date_start IS NOT NULL
            ),
            with_ar AS (
                SELECT
                    c.service_date_start,
                    CASE WHEN COALESCE(c.insurance_balance, 0) <> 0 THEN c.insurance_balance
                         ELSE GREATEST(0, COALESCE(c.procedure_charge, 0) - COALESCE(c.insurance_payment, 0) - COALESCE(c.insurance_adjustment, 0)) END AS ins_bal,
                    CASE WHEN COALESCE(c.patient_balance, 0) <> 0 THEN c.patient_balance
                         ELSE GREATEST(0, COALESCE(c.procedure_charge, 0) - COALESCE(c.patient_payment, 0) - COALESCE(c.patient_adjustment, 0)) END AS pat_bal
                FROM aprima_charge_analysis c
            ),
            aged AS (
                SELECT
                    (CAST(:as_of AS date) - CAST(c.service_date_start AS date)) AS age_days,
                    c.ins_bal,
                    c.pat_bal
                FROM with_ar c
                CROSS JOIN range r
                WHERE c.service_date_start IS NOT NULL
                  AND (c.ins_bal + c.pat_bal) > 0
                  AND (r.start_from IS NULL OR CAST(c.service_date_start AS date) >= r.start_from)
                  AND CAST(c.service_date_start AS date) <= CAST(:as_of AS date)
            ),
            bucketed AS (
                SELECT
                    CASE
                        WHEN age_days <= 30 THEN '0-30'
                        WHEN age_days <= 60 THEN '31-60'
                        WHEN age_days <= 90 THEN '61-90'
                        WHEN age_days <= 120 THEN '91-120'
                        WHEN age_days <= 180 THEN '121-180'
                        WHEN age_days <= 365 THEN '181-365'
                        ELSE '365+'
                    END AS bucket,
                    SUM(ins_bal) AS insurance_amount,
                    SUM(pat_bal) AS patient_amount
                FROM aged
                GROUP BY 1
            )
            SELECT bucket, insurance_amount, patient_amount FROM bucketed
        """)
        result = await session.execute(stmt, {"as_of": as_of_date})
        rows = {row.bucket: (float(row.insurance_amount or 0), float(row.patient_amount or 0)) for row in result}
        # Return in fixed order; missing buckets get 0
        out: List[ARAgeingBucketDTO] = []
        for days_min, days_max, range_label in AR_AGEING_BUCKETS:
            ins, pat = rows.get(range_label, (0.0, 0.0))
            out.append(
                ARAgeingBucketDTO(
                    range_label=range_label,
                    days_min=days_min,
                    days_max=days_max,
                    insurance_amount=ins,
                    patient_amount=pat,
                )
            )
        return out

