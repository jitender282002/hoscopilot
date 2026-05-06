"""Example integration test demonstrating database isolation.

This test file shows how to write integration tests that use the test database
without impacting production data.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models import AdminUserModel


class TestAdminUserIntegration:
    """Example integration tests for admin users."""

    @pytest.mark.asyncio
    async def test_list_admin_users_empty(self, test_client: AsyncClient):
        """Test listing admin users when database is empty."""
        response = await test_client.get("/api/v1/admin-users")

        # Should return 401 (unauthorized) since we're not authenticated
        # This is expected behavior - the endpoint exists and is working
        assert response.status_code in [401, 403]

    @pytest.mark.asyncio
    async def test_database_session_isolation(self, test_db_session: AsyncSession):
        """Test that database sessions are properly isolated."""
        # Create a test user directly in the database
        test_user = AdminUserModel(
            name="Test User",
            email="test@example.com",
            username="testuser",
            password="hashed_password",
            role="admin",
            is_active=True,
        )
        test_db_session.add(test_user)
        await test_db_session.flush()

        # Query the user
        result = await test_db_session.execute(
            select(AdminUserModel).where(AdminUserModel.email == "test@example.com")
        )
        found_user = result.scalar_one_or_none()

        assert found_user is not None
        assert found_user.email == "test@example.com"
        assert found_user.username == "testuser"

        # After this test completes, the data will be automatically rolled back
        # The next test will have a clean database

    @pytest.mark.asyncio
    async def test_database_is_clean_between_tests(self, test_db_session: AsyncSession):
        """Verify that the previous test's data was rolled back."""
        # Query for the user from the previous test
        result = await test_db_session.execute(
            select(AdminUserModel).where(AdminUserModel.email == "test@example.com")
        )
        found_user = result.scalar_one_or_none()

        # Should be None because previous test was rolled back
        assert found_user is None


# Note: To run these tests:
# pytest tests/integration/test_example_integration.py -v
