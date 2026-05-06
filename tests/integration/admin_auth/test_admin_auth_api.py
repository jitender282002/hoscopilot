"""Integration tests for Admin Authentication API endpoints."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch, Mock

import pytest
from httpx import AsyncClient

from app.domain.admin_users.entities import AdminUser
from app.domain.enums import AdminRoleEnum
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.domain.shared.value_objects.username import Username


@pytest.fixture
def sample_admin():
    """Create a sample admin user."""
    return AdminUser(
        id=1,
        email=Email("admin@example.com"),
        username=Username("adminuser"),
        password=HashedPassword(
            "$argon2id$v=19$m=194560,t=4,p=8$fQ+hVEpJSQnhnJNyjpEyhg$t8U0TQzoTk5RngM/GrFF6juUx2s9GW2TGgji1EhgQTc"
        ),
        name="Admin User",
        role=AdminRoleEnum.ADMIN,
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


class TestLoginAPI:
    """Integration tests for login API endpoint."""

    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient, sample_admin):
        """Test successful login."""
        # Mock the use case
        with patch(
            "app.presentation.v1.admin_users.dependencies.login_use_case"
        ) as mock_use_case_provider:
            mock_use_case = Mock()
            mock_use_case.execute = AsyncMock(
                return_value={
                    "access_token": "test_access_token",
                    "refresh_token": "test_refresh_token",
                    "token_type": "Bearer",
                    "expires_in": 3600,
                    "id": 1,
                    "email": "admin@example.com",
                    "name": "Admin User",
                    "username": "adminuser",
                    "role": "admin",
                }
            )
            mock_use_case_provider.return_value = mock_use_case

            # Act
            response = await client.post(
                "/api/v1/admin-users/auth/login",
                json={"email": "admin@example.com", "password": "TestPassword123"},
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert "access_token" in data
            assert "refresh_token" in data
            assert data["token_type"] == "Bearer"

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client: AsyncClient):
        """Test login with invalid credentials."""
        # Mock the use case to raise an exception
        with patch(
            "app.presentation.v1.admin_users.dependencies.login_use_case"
        ) as mock_use_case_provider:
            from app.domain.admin_users.exceptions import InvalidAdminCredentialsError

            mock_use_case = Mock()
            mock_use_case.execute = AsyncMock(
                side_effect=InvalidAdminCredentialsError("Invalid email or password")
            )
            mock_use_case_provider.return_value = mock_use_case

            # Act
            response = await client.post(
                "/api/v1/admin-users/auth/login",
                json={"email": "admin@example.com", "password": "WrongPassword"},
            )

            # Assert
            assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_missing_fields(self, client: AsyncClient):
        """Test login with missing required fields."""
        # Act
        response = await client.post(
            "/api/v1/admin-users/auth/login", json={"email": "admin@example.com"}
        )

        # Assert
        assert response.status_code == 422  # Validation error


class TestProfileAPI:
    """Integration tests for profile API endpoints."""

    @pytest.mark.asyncio
    async def test_get_profile_success(self, client: AsyncClient):
        """Test getting current admin profile."""
        # Mock authentication
        with patch("app.core.auth.get_current_admin_user") as mock_get_user:
            from app.core.auth import CurrentUser

            mock_get_user.return_value = CurrentUser(
                sub="1",
                role="admin",
                user_type="admin",
                name="Admin User",
                email="admin@example.com",
            )

            # Act
            response = await client.get(
                "/api/v1/admin-users/me",
                headers={"Authorization": "Bearer test_token"},
            )

            # Assert - Should not be 401 (unauthorized)
            assert response.status_code != 401

    @pytest.mark.asyncio
    async def test_get_profile_unauthorized(self, client: AsyncClient):
        """Test getting profile without authentication."""
        # Act
        response = await client.get("/api/v1/admin-users/me")

        # Assert
        assert response.status_code == 401


class TestPasswordResetAPI:
    """Integration tests for password reset API endpoints."""

    @pytest.mark.asyncio
    async def test_forgot_password_success(self, client: AsyncClient):
        """Test forgot password request."""
        # Mock the use case
        with patch(
            "app.presentation.v1.admin_users.dependencies.request_password_reset_use_case"
        ) as mock_use_case_provider:
            mock_use_case = Mock()
            mock_use_case.execute = AsyncMock(
                return_value={
                    "message": "If an account with that email exists, a password reset link has been sent."
                }
            )
            mock_use_case_provider.return_value = mock_use_case

            # Act
            response = await client.post(
                "/api/v1/password-reset-tokens/forgot-password",
                json={"email": "admin@example.com"},
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert "message" in data

    @pytest.mark.asyncio
    async def test_reset_password_success(self, client: AsyncClient):
        """Test password reset with valid token."""
        # Mock the use case
        with patch(
            "app.presentation.v1.admin_users.dependencies.reset_password_use_case"
        ) as mock_use_case_provider:
            mock_use_case = Mock()
            mock_use_case.execute = AsyncMock(
                return_value={
                    "id": 1,
                    "email": "admin@example.com",
                    "name": "Admin User",
                    "username": "adminuser",
                }
            )
            mock_use_case_provider.return_value = mock_use_case

            # Act
            response = await client.post(
                "/api/v1/password-reset-tokens/reset-password",
                json={
                    "token": "valid_reset_token",
                    "new_password": "NewPassword123",
                    "confirm_password": "NewPassword123",
                },
            )

            # Assert
            assert response.status_code == 200
