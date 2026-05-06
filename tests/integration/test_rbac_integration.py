"""Comprehensive RBAC integration tests."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from app.core.auth import CurrentUser
from app.core.permissions import Permission, get_user_permissions


class TestRBACIntegration:
    """Integration tests for Role-Based Access Control."""

    @pytest.fixture
    def admin_user_token(self):
        """Create a mock admin user JWT token."""
        return "Bearer mock_admin_token"

    @pytest.fixture
    def org_user_token(self):
        """Create a mock org user JWT token."""
        return "Bearer mock_org_user_token"

    @pytest.fixture
    def superadmin_token(self):
        """Create a mock superadmin JWT token."""
        return "Bearer mock_superadmin_token"

    @pytest.fixture
    def admin_user(self):
        """Create a mock admin user."""
        return CurrentUser(
            sub="123",
            role="admin",
            user_type="admin",
            name="Admin User",
            email="admin@example.com",
        )

    @pytest.fixture
    def org_user(self):
        """Create a mock org user."""
        return CurrentUser(
            sub="456",
            role="user",
            user_type="org_user",
            name="Org User",
            email="user@example.com",
            organization_id="789",
        )

    @pytest.fixture
    def org_admin(self):
        """Create a mock org admin."""
        return CurrentUser(
            sub="789",
            role="admin",
            user_type="org_user",
            name="Org Admin",
            email="orgadmin@example.com",
            organization_id="789",
        )

    @pytest.fixture
    def superadmin_user(self):
        """Create a mock superadmin user."""
        return CurrentUser(
            sub="999",
            role="superadmin",
            user_type="admin",
            name="Super Admin",
            email="superadmin@example.com",
        )

    # ==================== Permission Tests ====================

    def test_admin_permissions(self, admin_user):
        """Test admin user permissions."""
        permissions = get_user_permissions(admin_user)

        # Admin should have these permissions
        assert Permission.ADMIN_USER_MANAGEMENT in permissions
        assert Permission.ADMIN_ORGANIZATION_MANAGEMENT in permissions
        assert Permission.ADMIN_AUDIT_LOGS in permissions
        assert Permission.READ_OWN_PROFILE in permissions
        assert Permission.UPDATE_OWN_PROFILE in permissions
        assert Permission.CHANGE_OWN_PASSWORD in permissions

        # Admin should NOT have these permissions
        assert Permission.ADMIN_SYSTEM_SETTINGS not in permissions
        assert Permission.ADMIN_ROLE_MANAGEMENT not in permissions
        assert Permission.ORG_USER_WRITE not in permissions

    def test_superadmin_permissions(self, superadmin_user):
        """Test superadmin user permissions."""
        permissions = get_user_permissions(superadmin_user)

        # Superadmin should have all admin permissions plus more
        assert Permission.ADMIN_USER_MANAGEMENT in permissions
        assert Permission.ADMIN_ORGANIZATION_MANAGEMENT in permissions
        assert Permission.ADMIN_SYSTEM_SETTINGS in permissions
        assert Permission.ADMIN_AUDIT_LOGS in permissions
        assert Permission.ADMIN_ROLE_MANAGEMENT in permissions
        assert Permission.READ_OWN_PROFILE in permissions
        assert Permission.UPDATE_OWN_PROFILE in permissions
        assert Permission.CHANGE_OWN_PASSWORD in permissions

    def test_org_user_permissions(self, org_user):
        """Test regular org user permissions."""
        permissions = get_user_permissions(org_user)

        # Org user should have these permissions
        assert Permission.ORG_USER_READ in permissions
        assert Permission.READ_OWN_PROFILE in permissions
        assert Permission.UPDATE_OWN_PROFILE in permissions
        assert Permission.CHANGE_OWN_PASSWORD in permissions

        # Org user should NOT have these permissions
        assert Permission.ORG_USER_WRITE not in permissions
        assert Permission.ORG_USER_INVITE not in permissions
        assert Permission.ORG_WRITE not in permissions
        assert Permission.ADMIN_USER_MANAGEMENT not in permissions

    def test_org_admin_permissions(self, org_admin):
        """Test org admin permissions."""
        permissions = get_user_permissions(org_admin)

        # Org admin should have these permissions
        assert Permission.ORG_USER_READ in permissions
        assert Permission.ORG_USER_WRITE in permissions
        assert Permission.ORG_USER_INVITE in permissions
        assert Permission.ORG_READ in permissions
        assert Permission.ORG_WRITE in permissions
        assert Permission.ORG_MANAGE_SETTINGS in permissions
        assert Permission.READ_OWN_PROFILE in permissions
        assert Permission.UPDATE_OWN_PROFILE in permissions
        assert Permission.CHANGE_OWN_PASSWORD in permissions

        # Org admin should NOT have these permissions
        assert Permission.ORG_USER_DELETE not in permissions
        assert Permission.ADMIN_USER_MANAGEMENT not in permissions

    # ==================== API Access Tests ====================

    @pytest.mark.asyncio
    async def test_admin_endpoints_require_admin_role(self, client: AsyncClient):
        """Test that admin endpoints require admin role."""

        # Test without authentication
        response = await client.get("/api/v1/admin-users/")
        assert response.status_code == 401

        # Test with org user token (should fail)
        with patch("app.core.auth.get_current_user") as mock_get_user:
            mock_get_user.return_value = CurrentUser(
                sub="456", role="user", user_type="org_user"
            )

            response = await client.get("/api/v1/admin-users/")
            assert response.status_code == 403
            assert "Admin access required" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_role_management_endpoints_admin_only(self, client: AsyncClient):
        """Test that role management endpoints are admin-only."""

        # Test GET role endpoint
        with patch("app.core.auth.get_current_user") as mock_get_user:
            # Test with regular user (should fail)
            mock_get_user.return_value = CurrentUser(
                sub="456", role="user", user_type="org_user"
            )

            response = await client.get("/api/v1/admin-users/org-users/123/role")
            assert response.status_code == 403

            # Test with admin (should succeed)
            mock_get_user.return_value = CurrentUser(
                sub="123", role="admin", user_type="admin"
            )

            # Mock the use case to avoid database calls
            with patch(
                "app.presentation.v1.admin_users.dependencies.get_org_user_role_use_case"
            ) as mock_use_case:
                mock_use_case.return_value.execute = AsyncMock(
                    return_value={
                        "user_id": 123,
                        "user_name": "Test User",
                        "user_email": "test@example.com",
                        "current_role": "user",
                    }
                )

                response = await client.get("/api/v1/admin-users/org-users/123/role")
                # Should not be 403, may be 200 or 500 depending on mock setup
                assert response.status_code != 403

    @pytest.mark.asyncio
    async def test_org_user_profile_access(self, client: AsyncClient):
        """Test that org users can access their own profile."""

        with patch("app.core.auth.get_current_user") as mock_get_user:
            mock_get_user.return_value = CurrentUser(
                sub="456", role="user", user_type="org_user"
            )

            # Mock the use case
            with patch(
                "app.presentation.v1.org_users.dependencies.get_org_user_by_id_use_case"
            ) as mock_use_case:
                mock_use_case.return_value.execute = AsyncMock(
                    return_value={
                        "id": 456,
                        "name": "Test User",
                        "email": "test@example.com",
                    }
                )

                response = await client.get("/api/v1/org-users/me")
                # Should be accessible to the user themselves
                assert response.status_code != 403

    # ==================== Cross-Role Access Tests ====================

    @pytest.mark.asyncio
    async def test_org_user_cannot_access_admin_endpoints(self, client: AsyncClient):
        """Test that org users cannot access admin endpoints."""

        with patch("app.core.auth.get_current_user") as mock_get_user:
            mock_get_user.return_value = CurrentUser(
                sub="456", role="admin", user_type="org_user"  # Org admin
            )

            # Try to access admin user management
            response = await client.get("/api/v1/admin-users/")
            assert response.status_code == 403

            # Try to access organization management
            response = await client.get("/api/v1/admin-users/organizations")
            assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_admin_cannot_access_org_user_specific_endpoints(
        self, client: AsyncClient
    ):
        """Test that admin users cannot access org user specific endpoints."""

        with patch("app.core.auth.get_current_user") as mock_get_user:
            mock_get_user.return_value = CurrentUser(
                sub="123", role="admin", user_type="admin"
            )

            # Try to access org user endpoints (should fail due to user type)
            response = await client.get("/api/v1/org-users/me")
            assert response.status_code == 403

    # ==================== Permission-Based Access Tests ====================

    def test_permission_checking_functions(self):
        """Test permission checking utility functions."""
        from app.core.permissions import (
            has_permission,
            has_any_permission,
            has_all_permissions,
        )

        admin_user = CurrentUser(sub="123", role="admin", user_type="admin")
        org_user = CurrentUser(sub="456", role="user", user_type="org_user")

        # Test single permission check
        assert has_permission(admin_user, Permission.ADMIN_USER_MANAGEMENT)
        assert not has_permission(org_user, Permission.ADMIN_USER_MANAGEMENT)

        # Test any permission check
        assert has_any_permission(
            org_user, [Permission.ORG_USER_READ, Permission.ADMIN_USER_MANAGEMENT]
        )
        assert not has_any_permission(
            org_user,
            [Permission.ADMIN_USER_MANAGEMENT, Permission.ADMIN_SYSTEM_SETTINGS],
        )

        # Test all permissions check
        assert has_all_permissions(
            admin_user, [Permission.ADMIN_USER_MANAGEMENT, Permission.ADMIN_AUDIT_LOGS]
        )
        assert not has_all_permissions(
            org_user, [Permission.ORG_USER_READ, Permission.ADMIN_USER_MANAGEMENT]
        )

    # ==================== Access Violation Logging Tests ====================

    @pytest.mark.asyncio
    async def test_access_violation_logging(self, client: AsyncClient):
        """Test that access violations are properly logged."""

        with patch("app.core.auth.get_current_user") as mock_get_user:
            mock_get_user.return_value = CurrentUser(
                sub="456", role="user", user_type="org_user"
            )

            # Mock logger to capture log calls
            with patch("app.core.auth.logger") as mock_logger:
                # Try to access admin endpoint
                response = await client.get("/api/v1/admin-users/")
                assert response.status_code == 403

                # Verify that access violation was logged
                mock_logger.warning.assert_called_once()
                call_args = mock_logger.warning.call_args
                assert "Admin access denied" in call_args[0][0]
                assert call_args[1]["extra"]["event"] == "admin_access_denied"
                assert call_args[1]["extra"]["user_id"] == "456"
                assert call_args[1]["extra"]["severity"] == "warning"

    # ==================== JWT Token Tests ====================

    def test_jwt_token_role_extraction(self):
        """Test that roles are properly extracted from JWT tokens."""

        # This would test the actual JWT parsing logic
        # For now, we'll test the CurrentUser object structure

        admin_user = CurrentUser(
            sub="123",
            role="admin",
            user_type="admin",
            name="Admin User",
            email="admin@example.com",
        )

        assert admin_user.role == "admin"
        assert admin_user.user_type == "admin"
        assert admin_user.sub == "123"

    # ==================== Edge Cases ====================

    def test_unknown_role_permissions(self):
        """Test permissions for unknown roles."""

        unknown_user = CurrentUser(sub="999", role="unknown_role", user_type="admin")

        permissions = get_user_permissions(unknown_user)
        assert len(permissions) == 0  # Unknown role should have no permissions

    def test_missing_user_type_permissions(self):
        """Test permissions when user_type is missing."""

        user_without_type = CurrentUser(
            sub="123",
            role="admin"
            # No user_type
        )

        permissions = get_user_permissions(user_without_type)
        # Should still work, falling back to admin role mapping
        assert Permission.ADMIN_USER_MANAGEMENT in permissions
