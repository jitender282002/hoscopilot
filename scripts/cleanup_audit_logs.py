#!/usr/bin/env python3
"""
Audit Log Cleanup Script

This script cleans up old audit logs beyond the retention period.
Designed to be run as a scheduled job (monthly via cron/systemd).

Usage:
    python -m scripts.cleanup_audit_logs [--retention-days 365] [--dry-run]
"""

import argparse
import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.presentation import settings

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.bootstrap.application import get_container
from app.application.audit_logs.use_cases.cleanup_audit_logs import (
    CleanupAuditLogsUseCase,
)
from app.infrastructure.db.unit_of_work import UnitOfWork
from loguru import logger


def setup_logging():
    """Setup logging configuration."""
    log_dir = project_root / "logs"
    log_dir.mkdir(exist_ok=True)

    log_file = log_dir / "audit_cleanup.log"

    logger.add(
        log_file,
        rotation="10 MB",
        retention="30 days",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
    )


async def run_cleanup(retention_days: int, dry_run: bool = False) -> dict:
    """
    Run audit log cleanup.

    Args:
        retention_days: Number of days to retain logs
        dry_run: If True, only show what would be deleted

    Returns:
        Cleanup result dictionary
    """
    logger.info(
        f"Starting audit log cleanup (dry_run={dry_run}, retention_days={retention_days})"
    )

    try:
        container = get_container()
        async with container(UnitOfWork) as uow:
            cleanup_use_case = CleanupAuditLogsUseCase(uow.session)

            if dry_run:
                # Count what would be deleted
                cutoff_date = datetime.now(timezone.utc) - timedelta(
                    days=retention_days
                )
                from app.infrastructure.db.models.audit_log import AuditLogModel

                count_query = (
                    uow.session.query(AuditLogModel)
                    .filter(AuditLogModel.created_at < cutoff_date)
                    .filter(AuditLogModel.deleted_at.is_(None))
                )
                logs_to_delete = count_query.count()

                result = {
                    "success": True,
                    "deleted_count": logs_to_delete,
                    "retention_days": retention_days,
                    "cutoff_date": cutoff_date.isoformat(),
                    "dry_run": True,
                    "message": f"Would delete {logs_to_delete} audit logs older than {retention_days} days",
                }

                logger.info(f"Dry run: Would delete {logs_to_delete} audit logs")
                return result

            # Perform actual cleanup
            result = await cleanup_use_case.execute(retention_days)
            logger.info(f"Cleanup completed: {result}")
            return result

    except Exception as e:
        logger.error(f"Audit log cleanup failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "retention_days": retention_days,
            "dry_run": dry_run,
            "message": "Audit log cleanup failed",
        }


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Clean up old audit logs beyond retention period"
    )
    parser.add_argument(
        "--retention-days",
        type=int,
        default=None,
        help=f"Number of days to retain audit logs (default: {settings.AUDIT_LOG_RETENTION_DAYS})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting",
    )
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

    args = parser.parse_args()

    # Setup logging
    setup_logging()

    if args.verbose:
        logger.remove()
        logger.add(sys.stderr, level="INFO")

    retention_days = args.retention_days or settings.AUDIT_LOG_RETENTION_DAYS

    print("🧹 Audit Log Cleanup Script")
    print(f"📅 Retention period: {retention_days} days")
    print(f"🔍 Dry run: {args.dry_run}")
    print()

    # Run cleanup
    result = asyncio.run(run_cleanup(retention_days, args.dry_run))

    if result["success"]:
        print(f"✅ {result['message']}")
        if args.dry_run:
            print(f"📊 Logs to delete: {result['deleted_count']}")
        else:
            print(f"📊 Logs deleted: {result['deleted_count']}")
        print(f"📅 Cutoff date: {result['cutoff_date']}")

        # Exit with appropriate code
        if args.dry_run and result["deleted_count"] > 0:
            sys.exit(0)  # Success, logs would be deleted
        elif not args.dry_run and result["deleted_count"] > 0:
            sys.exit(0)  # Success, logs were deleted
        else:
            sys.exit(0)  # Success, no logs to delete
    else:
        print(f"❌ Cleanup failed: {result.get('error', 'Unknown error')}")
        sys.exit(1)


if __name__ == "__main__":
    main()
