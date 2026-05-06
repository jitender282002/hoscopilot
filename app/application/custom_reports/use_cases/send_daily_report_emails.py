"""Use case: send daily report emails for all custom reports with send_email_daily=True.

Run this at the scheduled time (e.g. 11:00 AM CST) to generate each report for the day
and email it to the report creator.
"""

from datetime import date
from typing import Any, List, Optional, Tuple

from loguru import logger

from app.application.custom_reports.dto.request import GenerateReportDataDTO
from app.application.custom_reports.use_cases.export_report_data import ExportReportDataUseCase
from app.domain.custom_reports.interfaces import CustomReportRepositoryInterface
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class SendDailyReportEmailsUseCase:
    """Send report emails for all custom reports that have send_email_daily=True."""

    def __init__(
        self,
        report_repository: CustomReportRepositoryInterface,
        export_use_case: ExportReportDataUseCase,
        admin_user_repository: Any,  # needs get_by_id(user_id) -> Optional[AdminUser]
        unit_of_work: UnitOfWork,
        logger_instance: Any = None,
    ) -> None:
        self._report_repository = report_repository
        self._export_use_case = export_use_case
        self._admin_user_repository = admin_user_repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, for_date: Optional[date] = None) -> dict:
        """
        Find all reports with send_email_daily=True, generate each for for_date (default today),
        and send the export by email to the report creator.
        Returns {"sent": n, "skipped": m, "errors": [...]}.
        """
        if for_date is None:
            for_date = date.today()
        date_str = for_date.isoformat()
        sent = 0
        skipped = 0
        errors: List[str] = []

        async with self._unit_of_work:
            reports = await self._report_repository.find_with_daily_email_enabled()
            if not reports:
                self._logger.info("No custom reports with send_email_daily=True")
                return {"sent": 0, "skipped": 0, "errors": []}
            to_send: List[Tuple[Any, str]] = []  # (report, email)
            for report in reports:
                if not report.created_by:
                    skipped += 1
                    errors.append(f"Report {report.id} ({report.report_name}): no created_by")
                    continue
                admin_user = await self._admin_user_repository.get_by_id(report.created_by)
                email = str(admin_user.email) if admin_user else None
                if not email:
                    skipped += 1
                    errors.append(f"Report {report.id} ({report.report_name}): no email for user {report.created_by}")
                    continue
                to_send.append((report, email))

        for report, email in to_send:
            try:
                dto = GenerateReportDataDTO(
                    report_id=report.id,
                    start_date=date_str,
                    end_date=date_str,
                    limit=10000,
                    send_email=True,
                    email_to=[email],
                )
                await self._export_use_case.execute(
                    dto=dto,
                    export_format="csv",
                    organization_id=report.organization_id,
                )
                sent += 1
                self._logger.info(f"Daily report email sent: {report.report_name} -> {email}")
            except Exception as e:
                errors.append(f"Report {report.id} ({report.report_name}): {e}")
                self._logger.warning(f"Failed to send daily report {report.id}: {e}", exc_info=True)

        return {"sent": sent, "skipped": skipped, "errors": errors}
