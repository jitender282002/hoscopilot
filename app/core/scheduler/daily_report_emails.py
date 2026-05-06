"""In-app scheduler: run daily custom report emails at configured time (e.g. 11:00 AM CST)."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from loguru import logger

from app.core.types import AcuronFastAPI


def _parse_schedule_time(time_str: str) -> tuple[int, int]:
    """Parse 'HH:MM' (24h) into (hour, minute). Default 11, 0."""
    try:
        part = time_str.strip().split(":")
        h = int(part[0]) if part else 11
        m = int(part[1]) if len(part) > 1 else 0
        return (h, m)
    except (ValueError, IndexError):
        return (11, 0)


def _seconds_until_next_run(tz_name: str, hour: int, minute: int) -> float:
    """Seconds until the next occurrence of hour:minute in the given timezone."""
    tz = ZoneInfo(tz_name)
    now = datetime.now(tz)
    today = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if now >= today:
        next_run = today + timedelta(days=1)
    else:
        next_run = today
    return (next_run - now).total_seconds()


async def _run_daily_report_email_job(app: AcuronFastAPI) -> None:
    """Build SendDailyReportEmailsUseCase from container and execute once."""
    if not hasattr(app.state, "container"):
        logger.warning("No container in app.state; skipping daily report email job")
        return
    container = app.state.container
    try:
        from app.application.custom_reports.use_cases import SendDailyReportEmailsUseCase
        from app.application.custom_reports.use_cases.export_report_data import ExportReportDataUseCase
        from app.infrastructure.custom_reports.repository_impl import CustomReportRepositoryImpl

        uow = container.unit_of_work()
        report_repo = CustomReportRepositoryImpl(uow)
        email_service = container.email_service()
        export_uc = ExportReportDataUseCase(
            repository=report_repo,
            unit_of_work=uow,
            email_service=email_service,
        )
        admin_repo = container.admin_user_repository()
        use_case = SendDailyReportEmailsUseCase(
            report_repository=report_repo,
            export_use_case=export_uc,
            admin_user_repository=admin_repo,
            unit_of_work=uow,
        )
        result = await use_case.execute()
        logger.info(
            f"Daily report emails job finished: sent={result.get('sent', 0)}, "
            f"skipped={result.get('skipped', 0)}, errors={len(result.get('errors', []))}"
        )
        if result.get("errors"):
            for err in result["errors"][:5]:
                logger.warning(f"Daily report email error: {err}")
            if len(result["errors"]) > 5:
                logger.warning(f"... and {len(result['errors']) - 5} more errors")
    except Exception as e:
        logger.error(f"Daily report email job failed: {e}", exc_info=True)


async def daily_report_email_scheduler_loop(app: AcuronFastAPI) -> None:
    """
    Background loop: wait until next scheduled time (e.g. 11:00 AM CST),
    run the daily report email job, then repeat.
    """
    from app.core.config import get_settings

    settings = get_settings()
    tz_name = getattr(settings, "REPORT_TIMEZONE", None) or "America/Chicago"
    time_str = getattr(settings, "CUSTOM_REPORT_EMAIL_SCHEDULE_TIME", None) or "11:00"
    hour, minute = _parse_schedule_time(time_str)

    logger.info(
        f"Daily report email scheduler started: run at {hour:02d}:{minute:02d} {tz_name}"
    )
    while True:
        try:
            delay = _seconds_until_next_run(tz_name, hour, minute)
            if delay > 0:
                logger.debug(f"Next daily report email run in {delay / 3600:.2f} hours")
                await asyncio.sleep(delay)
            await _run_daily_report_email_job(app)
            # After running, wait at least 60s before computing next run to avoid double-run
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            logger.info("Daily report email scheduler cancelled")
            break
        except Exception as e:
            logger.error(f"Daily report email scheduler error: {e}", exc_info=True)
            await asyncio.sleep(300)  # 5 min backoff before retry
