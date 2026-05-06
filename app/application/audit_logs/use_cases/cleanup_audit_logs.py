import asyncio
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from loguru import logger
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import func

from app.core.config import Settings
from app.domain.system.events import event_cleanup_performed
from app.infrastructure.db.models.audit_log import AuditLogModel


class CleanupAuditLogsUseCase:
    """Use case for cleaning up old audit logs beyond retention period."""

    def __init__(self, session: AsyncSession, settings: Settings):
        self.session: AsyncSession = session
        self.settings = settings

    async def execute(self, retention_days: Optional[int] = None) -> Dict[str, Any]:
        """
        Clean up audit logs older than the retention period.

        Args:
            retention_days: Number of days to retain logs. Defaults to AUDIT_LOG_RETENTION_DAYS.

        Returns:
            Dict with cleanup results including deleted count and date range.
        """
        retention_days = retention_days or self.settings.AUDIT_LOG_RETENTION_DAYS
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=retention_days)
        start_time = time.time()

        logger.info(f"Starting audit log cleanup for logs older than {cutoff_date}")

        try:
            # Count logs to be deleted
            count_query = (
                select(func.count())
                .select_from(AuditLogModel)
                .where(
                    AuditLogModel.created_at < cutoff_date,
                    AuditLogModel.deleted_at.is_(None),
                )
            )
            logs_to_delete = (await self.session.execute(count_query)).scalar()

            if logs_to_delete == 0:
                logger.info("No audit logs to clean up")
                return {
                    "success": True,
                    "deleted_count": 0,
                    "retention_days": retention_days,
                    "cutoff_date": cutoff_date.isoformat(),
                    "message": "No audit logs older than retention period",
                }

            # Perform batched soft delete
            batch_size = self.settings.AUDIT_LOG_BATCH_SIZE
            total_deleted = 0
            current_batch = 0
            has_more = True

            logger.info(
                f"Starting batch deletion of ~{logs_to_delete} logs in batches of {batch_size} "
                f"(configured via AUDIT_LOG_BATCH_SIZE)"
            )

            while has_more:
                # Get a batch of IDs to delete
                stmt = (
                    select(AuditLogModel.id)
                    .where(
                        AuditLogModel.created_at < cutoff_date,
                        AuditLogModel.deleted_at.is_(None),
                    )
                    .limit(batch_size)
                    .order_by(AuditLogModel.id)  # Ensure consistent ordering
                )

                result = await self.session.execute(stmt)
                batch_ids = [row[0] for row in result]

                if not batch_ids:
                    has_more = False
                    continue

                # Update the batch
                update_stmt = (
                    update(AuditLogModel)
                    .where(AuditLogModel.id.in_(batch_ids))
                    .values(deleted_at=datetime.now(timezone.utc))
                    .execution_options(synchronize_session=False)
                )

                result = await self.session.execute(update_stmt)
                batch_count = result.rowcount
                total_deleted += batch_count
                current_batch += 1

                # Commit after each batch
                await self.session.commit()

                logger.info(
                    f"Batch {current_batch}: Deleted {batch_count} logs "
                    f"(total: {total_deleted}/{logs_to_delete})"
                )

                # Small delay to prevent database overload
                if len(batch_ids) == batch_size:
                    await asyncio.sleep(0.1)
                else:
                    has_more = False

            delete_query = total_deleted
            logger.info(
                f"Successfully marked {delete_query} audit logs for deletion in {current_batch} batches"
            )

            # Create audit event for cleanup operation
            cleanup_event = event_cleanup_performed(
                cleanup_type="audit_logs",
                records_deleted=delete_query,
                cleanup_duration_seconds=time.time() - start_time,
                actor_id=None,  # System operation
            )

            # Note: This would need to be published through the event publisher
            # but for now we'll just log it
            logger.info(f"Cleanup event created: {cleanup_event}")

            return {
                "success": True,
                "deleted_count": delete_query,
                "retention_days": retention_days,
                "cutoff_date": cutoff_date.isoformat(),
                "message": f"Cleaned up {delete_query} audit logs older than {retention_days} days",
            }

        except Exception as e:
            logger.error(f"Failed to cleanup audit logs: {e}")
            await self.session.rollback()
            return {
                "success": False,
                "deleted_count": 0,
                "retention_days": retention_days,
                "cutoff_date": cutoff_date.isoformat(),
                "error": str(e),
                "message": "Failed to cleanup audit logs",
            }
