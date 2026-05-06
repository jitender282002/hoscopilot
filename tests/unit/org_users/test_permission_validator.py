"""Unit tests for simplified PermissionValidator service."""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch
import pytest

from app.domain.org_users.services.permission_validator import (
    PermissionValidator,
)
from app.domain.enums import AdminRoleEnum, OrgUserRoleEnum
from app.core.permissions import Permission


class TestPermissionValidator:
    """Test cases for the simplified PermissionValidator."""

    @pytest.fixture
    def permission_validator(self):
        """Create permission validator with mocked dependencies."""
        mock_session_factory = Mock()
        mock_session_factory.return_value = AsyncMock()
        return PermissionValidator(session_factory=mock_session_factory)

    @pytest.fixture
    def mock_session(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_validate_permissions_always_valid(
        self, permission_validator, mock_session
    ):
        """Test validating permissions (always returns valid in new impl)."""
        permissions = ["read", "write"]
        result = await permission_validator.validate_permissions(
            permissions, mock_session
        )

        assert result.is_valid is True
        assert result.valid_permissions == permissions
        assert result.invalid_permissions == []
        assert result.warnings == []

    @pytest.mark.asyncio
    async def test_get_user_permissions_admin_role_string(
        self, permission_validator, mock_session
    ):
        """Test getting permissions for an admin role using string."""
        # We need to mock ROLE_PERMISSIONS for deterministic testing
        mock_perms = {AdminRoleEnum.ADMIN: {Permission.ADMIN_READ, Permission.ORG_READ}}

        with patch.dict(
            "app.domain.org_users.services.permission_validator.ROLE_PERMISSIONS",
            mock_perms,
            clear=True,
        ):
            result = await permission_validator.get_user_permissions(
                user_id=1,
                user_role="admin",  # String "admin" maps to AdminRoleEnum.ADMIN
                organization_id=1,
                user_type="admin",
                session=mock_session,
            )

            assert result == {Permission.ADMIN_READ.value, Permission.ORG_READ.value}

    @pytest.mark.asyncio
    async def test_get_user_permissions_org_user_role_enum(
        self, permission_validator, mock_session
    ):
        """Test getting permissions for an org user role using Enum."""
        mock_perms = {OrgUserRoleEnum.USER: {Permission.USER_READ}}

        with patch.dict(
            "app.domain.org_users.services.permission_validator.ROLE_PERMISSIONS",
            mock_perms,
            clear=True,
        ):
            result = await permission_validator.get_user_permissions(
                user_id=1,
                user_role=OrgUserRoleEnum.USER,
                organization_id=1,
                user_type="org_user",
                session=mock_session,
            )

            assert result == {Permission.USER_READ.value}

    @pytest.mark.asyncio
    async def test_get_user_permissions_superadmin(
        self, permission_validator, mock_session
    ):
        """Test getting permissions for superadmin (returns all)."""
        # Superadmin check happens before usage of ROLE_PERMISSIONS dict
        result = await permission_validator.get_user_permissions(
            user_id=1,
            user_role="superadmin",
            organization_id=1,
            user_type="admin",
            session=mock_session,
        )

        # Verify it has all permissions
        assert len(result) == len(Permission)
        assert Permission.ADMIN_DELETE.value in result

    @pytest.mark.asyncio
    async def test_get_user_permissions_unknown_role(
        self, permission_validator, mock_session
    ):
        """Test getting permissions for unknown role returns empty set."""
        result = await permission_validator.get_user_permissions(
            user_id=1,
            user_role="unknown_role_xyz",
            organization_id=1,
            user_type="org_user",
            session=mock_session,
        )

        assert result == set()
