from datetime import timezone
from typing import Optional

import typer
from loguru import logger

from app.application.audit.logs.use_cases.check_audit_logs import CheckAuditLogsUseCase
from app.application.audit.logs.use_cases.cleanup_audit_logs import (
    CleanupAuditLogsUseCase,
)
from app.bootstrap.application import ApplicationContainer
from app.infrastructure.db.unit_of_work import UnitOfWork

audit_cli = typer.Typer(
    help="Audit log management commands",
    pretty_exceptions_enable=False,
)


def get_audit_container():
    """Get the application container for audit operations."""
    container = ApplicationContainer()
    container.wire(
        modules=[
            "app.bootstrap.cli.audit_logs",
        ]
    )
    return container


@audit_cli.command(name="cleanup")
def cleanup_audit_logs(
    retention_days: Optional[int] = typer.Option(
        None,
        "--retention-days",
        "-r",
        help="Number of days to retain audit logs (default: from config)",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        "-d",
        help="Show what would be deleted without actually deleting",
    ),
):
    """Clean up old audit logs beyond retention period."""
    typer.echo("🧹 Starting audit log cleanup...")

    async def run_cleanup():
        container = get_audit_container()
        async with container(UnitOfWork) as uow:
            from app.core.config import get_settings
            from sqlalchemy import select, func

            settings = get_settings()
            cleanup_use_case = CleanupAuditLogsUseCase(uow.session, settings)

            if dry_run:
                # Just count what would be deleted
                from datetime import datetime, timedelta
                from app.infrastructure.db.models.audit.log import AuditLogModel

                retention_days = retention_days or settings.AUDIT_LOG_RETENTION_DAYS
                cutoff_date = datetime.now(timezone.utc) - timedelta(
                    days=retention_days
                )

                stmt = (
                    select(func.count())
                    .select_from(AuditLogModel)
                    .where(AuditLogModel.created_at < cutoff_date)
                    .where(AuditLogModel.deleted_at.is_(None))
                )
                logs_to_delete = uow.session.scalar(stmt)

                typer.echo(
                    f"📊 Dry run: Would delete {logs_to_delete} audit logs older than {retention_days} days"
                )
                typer.echo(
                    f"📅 Cutoff date: {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}"
                )
                return

            result = await cleanup_use_case.execute(retention_days)

            if result["success"]:
                typer.echo(f"✅ {result['message']}")
                typer.echo(f"📊 Logs deleted: {result['deleted_count']}")
                typer.echo(f"📅 Retention period: {result['retention_days']} days")
                typer.echo(f"🕐 Cutoff date: {result['cutoff_date']}")
            else:
                typer.echo(f"❌ Cleanup failed: {result.get('error', 'Unknown error')}")
                raise typer.Exit(1)

    import asyncio

    try:
        asyncio.run(run_cleanup())
    except Exception as e:
        logger.error(f"Audit log cleanup failed: {e}")
        typer.echo(f"❌ Cleanup failed: {e}")
        raise typer.Exit(1)


@audit_cli.command(name="check")
def check_audit_logs(
    check_minutes: int = typer.Option(
        15,
        "--check-minutes",
        "-m",
        help="Time window in minutes to check for anomalies",
    ),
    output_format: str = typer.Option(
        "table", "--format", "-f", help="Output format: table, json, or summary"
    ),
):
    """Check audit logs for security anomalies."""
    typer.echo("🔍 Checking audit logs for anomalies...")

    async def run_check():
        container = get_audit_container()
        async with container(UnitOfWork) as uow:
            check_use_case = CheckAuditLogsUseCase(uow.session)
            result = await check_use_case.execute(check_minutes)

            if not result["success"]:
                typer.echo(f"❌ Check failed: {result.get('error', 'Unknown error')}")
                raise typer.Exit(1)

            if output_format == "json":
                import json

                typer.echo(json.dumps(result, indent=2))
            elif output_format == "summary":
                _print_summary(result)
            else:  # table format
                _print_table(result)

    import asyncio

    try:
        asyncio.run(run_check())
    except Exception as e:
        logger.error(f"Audit log check failed: {e}")
        typer.echo(f"❌ Check failed: {e}")
        raise typer.Exit(1)


def _print_summary(result: dict):
    """Print a summary of audit check results."""
    typer.echo("\n📊 Audit Check Summary")
    typer.echo(f"⏰ Time window: Last {result['check_minutes']} minutes")
    typer.echo(f"🔍 Total anomalies: {result['total_anomalies']}")

    severity_counts = result["severity_counts"]
    if severity_counts["critical"] > 0:
        typer.echo(f"🚨 Critical: {severity_counts['critical']}")
    if severity_counts["warning"] > 0:
        typer.echo(f"  Warnings: {severity_counts['warning']}")
    if severity_counts["info"] > 0:
        typer.echo(f"ℹ️  Info: {severity_counts['info']}")

    if result["total_anomalies"] == 0:
        typer.echo("✅ No security anomalies detected")


def _print_table(result: dict):
    """Print audit check results in table format."""
    from tabulate import tabulate

    typer.echo("\n📊 Audit Check Results")
    typer.echo(f"⏰ Time window: Last {result['check_minutes']} minutes")
    typer.echo(f"🔍 Total anomalies: {result['total_anomalies']}")

    if result["total_anomalies"] == 0:
        typer.echo("✅ No security anomalies detected")
        return

    # Group anomalies by type
    anomaly_groups = {}
    for anomaly in result["anomalies"]:
        anomaly_type = anomaly["type"]
        if anomaly_type not in anomaly_groups:
            anomaly_groups[anomaly_type] = []
        anomaly_groups[anomaly_type].append(anomaly)

    for anomaly_type, anomalies in anomaly_groups.items():
        typer.echo(f"\n🔸 {anomaly_type.replace('_', ' ').title()} ({len(anomalies)})")

        table_data = []
        for anomaly in anomalies:
            table_data.append(
                [
                    anomaly.get("severity", "info"),
                    anomaly.get("ip_address", "N/A"),
                    anomaly.get("count", "N/A"),
                    anomaly.get("message", anomaly.get("type", "N/A")),
                ]
            )

        headers = ["Severity", "IP Address", "Count", "Description"]
        typer.echo(tabulate(table_data, headers=headers, tablefmt="grid"))


@audit_cli.command(name="stats")
def audit_stats(
    days: int = typer.Option(7, "--days", "-d", help="Number of days to analyze")
):
    """Show audit log statistics."""
    typer.echo(f"📈 Analyzing audit log statistics for the last {days} days...")

    async def run_stats():
        from datetime import datetime, timedelta
        from sqlalchemy import func
        from app.infrastructure.db.models.audit.log import AuditLogModel

        container = get_audit_container()
        async with container(UnitOfWork) as uow:
            start_date = datetime.now(timezone.utc) - timedelta(days=days)

            # Total logs
            total_logs = uow.session.scalar(
                select(func.count())
                .select_from(AuditLogModel)
                .where(AuditLogModel.created_at >= start_date)
                .where(AuditLogModel.deleted_at.is_(None))
            )

            # Logs by severity
            severity_stats = uow.session.execute(
                select(
                    AuditLogModel.severity, func.count(AuditLogModel.id).label("count")
                )
                .where(AuditLogModel.created_at >= start_date)
                .where(AuditLogModel.deleted_at.is_(None))
                .group_by(AuditLogModel.severity)
            ).all()

            # Logs by action
            action_stats = uow.session.execute(
                select(
                    AuditLogModel.action, func.count(AuditLogModel.id).label("count")
                )
                .where(AuditLogModel.created_at >= start_date)
                .where(AuditLogModel.deleted_at.is_(None))
                .group_by(AuditLogModel.action)
                .order_by(func.count(AuditLogModel.id).desc())
                .limit(10)
            ).all()

            # Failed logins
            failed_logins = uow.session.scalar(
                select(func.count())
                .select_from(AuditLogModel)
                .where(AuditLogModel.created_at >= start_date)
                .where(AuditLogModel.deleted_at.is_(None))
                .where(AuditLogModel.action == "LOGIN_FAILED")
            )

            typer.echo(f"\n📊 Audit Log Statistics (Last {days} days)")
            typer.echo(f"📝 Total logs: {total_logs}")
            typer.echo(f"❌ Failed logins: {failed_logins}")

            typer.echo("\n🎯 By Severity:")
            for severity, count in severity_stats:
                emoji = {"CRITICAL": "🚨", "WARNING": "", "INFO": "ℹ️"}.get(
                    severity.value, "📋"
                )
                typer.echo(f"{emoji} {severity.value}: {count}")

            typer.echo("\n🔧 Top Actions:")
            for action, count in action_stats:
                typer.echo(f"📋 {action.value}: {count}")

    import asyncio

    try:
        asyncio.run(run_stats())
    except Exception as e:
        logger.error(f"Stats command failed: {e}")
        typer.echo(f"❌ Stats failed: {e}")
        raise typer.Exit(1)
