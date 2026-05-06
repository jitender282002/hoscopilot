"""
Integration test to verify audit logs are being persisted after the fix.

This test will:
1. Create a test admin user
2. Trigger a login event
3. Verify the audit log was persisted to the database
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime, timezone

# Add the app directory to the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from app.bootstrap.application import ApplicationContainer
from app.infrastructure.db.models.audit_log import AuditLogModel
from app.infrastructure.db.models.admin_user import AdminUserModel
from app.domain.admin_users.events import event_login
from app.domain.admin_users.entities import AdminUser
from app.domain.enums import AdminRoleEnum


async def test_audit_log_persistence():
    """Test that audit logs are persisted when events are published."""

    # Initialize the application container
    container = ApplicationContainer()
    container.wire(modules=[__name__])

    # Get dependencies
    session_factory = container.db_session_factory().session_factory
    unit_of_work = container.unit_of_work()
    password_service = container.password_service()

    print("=" * 60)
    print("AUDIT LOG PERSISTENCE TEST")
    print("=" * 60)

    # Step 1: Create a test admin user
    print("\n1. Creating test admin user...")

    test_email = f"test_audit_{datetime.now(timezone.utc).timestamp()}@example.com"
    test_username = f"test_audit_{datetime.now(timezone.utc).timestamp()}"
    hashed_password = password_service.hash("TestPassword123!")

    async with unit_of_work as uow:
        # Create admin user model
        admin_model = AdminUserModel(
            email=test_email,
            username=test_username,
            name="Test Audit User",
            password=hashed_password.value,  # Use .value to get the string
            role=AdminRoleEnum.ADMIN,
            is_active=True,
        )

        uow.session.add(admin_model)
        await uow.session.flush()

        # Get the created user ID
        created_user_id = admin_model.id

        print(f"   ✓ Created admin user with ID: {created_user_id}")

        # Step 2: Create and collect a login event
        print("\n2. Creating and collecting login event...")

        # Create domain entity from model
        admin_entity = AdminUser(
            id=admin_model.id,
            email=admin_model.email,
            username=admin_model.username,
            name=admin_model.name,
            password=admin_model.password,
            role=admin_model.role,
            is_active=admin_model.is_active,
            created_at=admin_model.created_at,
            updated_at=admin_model.updated_at,
        )

        # Create login event
        login_event = event_login(
            user=admin_entity, ip_address="127.0.0.1", user_agent="Test User Agent"
        )

        # Collect the event
        uow.collect([login_event])

        print(f"   ✓ Collected login event for user {created_user_id}")

        # Step 3: Commit (this should publish events and persist audit logs)
        print(
            "\n3. Committing transaction (events should be published before commit)..."
        )

        await uow.commit()

        print("   ✓ Transaction committed")

    # Step 4: Verify audit log was persisted
    print("\n4. Verifying audit log was persisted...")

    async with session_factory() as session:
        # Query for the audit log
        stmt = (
            select(AuditLogModel)
            .where(AuditLogModel.actor_admin_id == created_user_id)
            .order_by(AuditLogModel.created_at.desc())
        )

        result = await session.execute(stmt)
        audit_logs = result.unique().scalars().all()

        if audit_logs:
            print(
                f"   ✓ Found {len(audit_logs)} audit log(s) for user {created_user_id}"
            )

            for log in audit_logs:
                print("\n   Audit Log Details:")
                print(f"   - ID: {log.id}")
                print(f"   - Action: {log.action}")
                print(f"   - Target Type: {log.target_type}")
                print(f"   - Target ID: {log.target_id}")
                print(f"   - Actor Admin ID: {log.actor_admin_id}")
                print(f"   - Severity: {log.severity}")
                print(f"   - IP Address: {log.ip_address}")
                print(f"   - User Agent: {log.user_agent}")
                print(f"   - Created At: {log.created_at}")

            print("\n" + "=" * 60)
            print("✅ SUCCESS: Audit logs are being persisted correctly!")
            print("=" * 60)
            return True
        else:
            print(f"   ✗ No audit logs found for user {created_user_id}")
            print("\n" + "=" * 60)
            print("❌ FAILURE: Audit logs are NOT being persisted!")
            print("=" * 60)
            return False


if __name__ == "__main__":
    try:
        result = asyncio.run(test_audit_log_persistence())
        sys.exit(0 if result else 1)
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
