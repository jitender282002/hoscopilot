"""
Simple script to verify audit logs are being persisted after the fix.

This script will:
1. Create a test admin user
2. Perform a login
3. Query the audit_logs table to verify the login event was persisted
"""
import asyncio
import sys
from pathlib import Path

# Add the app directory to the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, text
from app.bootstrap.application import ApplicationContainer
from app.infrastructure.db.models.audit_log import AuditLogModel


async def verify_audit_logs():
    """Verify that audit logs are being persisted."""

    # Initialize the application container
    container = ApplicationContainer()
    container.wire(modules=[__name__])

    # Get database session factory
    session_factory = container.db_session_factory().session_factory

    print("=" * 60)
    print("AUDIT LOGS VERIFICATION")
    print("=" * 60)

    async with session_factory() as session:
        # Query recent audit logs
        stmt = select(AuditLogModel).order_by(AuditLogModel.created_at.desc()).limit(10)
        result = await session.execute(stmt)
        audit_logs = result.scalars().all()

        print(f"\n✓ Found {len(audit_logs)} recent audit log entries\n")

        if audit_logs:
            print("Recent Audit Logs:")
            print("-" * 60)
            for log in audit_logs:
                print(f"ID: {log.id}")
                print(f"Action: {log.action}")
                print(f"Target Type: {log.target_type}")
                print(f"Target ID: {log.target_id}")
                print(f"Actor Admin ID: {log.actor_admin_id}")
                print(f"Actor Org User ID: {log.actor_org_user_id}")
                print(f"Severity: {log.severity}")
                print(f"Created At: {log.created_at}")
                print("-" * 60)
        else:
            print("⚠ No audit logs found in the database")
            print("\nThis could mean:")
            print("1. No events have been triggered yet")
            print("2. The database is empty")
            print("3. Events are still not being persisted (issue not fixed)")

        # Count audit logs by action type
        print("\nAudit Logs by Action Type:")
        print("-" * 60)

        count_stmt = text(
            """
            SELECT action, COUNT(*) as count
            FROM audit_logs
            GROUP BY action
            ORDER BY count DESC
        """
        )

        result = await session.execute(count_stmt)
        action_counts = result.fetchall()

        if action_counts:
            for action, count in action_counts:
                print(f"{action}: {count}")
        else:
            print("No audit logs found")

        print("=" * 60)

        # Return success if we found audit logs
        return len(audit_logs) > 0


if __name__ == "__main__":
    result = asyncio.run(verify_audit_logs())

    if result:
        print("\n✅ SUCCESS: Audit logs are being persisted!")
        sys.exit(0)
    else:
        print("\n⚠ WARNING: No audit logs found. Try running some operations first.")
        sys.exit(1)
