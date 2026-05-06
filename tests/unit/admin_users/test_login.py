"""Unit tests for admin login functionality."""

from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock, patch

import pytest

from app.application.admin_users.dto.request.auth import LoginAdminDTO
from app.application.admin_users.dto.response.auth import AdminLoginResponseDTO
from app.application.admin_users.use_cases.login import LoginAdminUseCase
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.exceptions import (
    AdminInactiveError,
    InvalidAdminCredentialsError,
)
from app.domain.enums import AdminRoleEnum
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.domain.shared.value_objects.username import Username


class TestLoginAdminUseCase:
    """Test cases for LoginAdminUseCase."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        repo = Mock()
        repo.get_by_email = AsyncMock()
        repo.get_by_username = AsyncMock()
        repo.verify_credentials = AsyncMock()
        repo.update = AsyncMock()
        return repo

    @pytest.fixture
    def mock_unit_of_work(self):
        """Create a mock unit of work."""
        uow = Mock()
        uow.__aenter__ = AsyncMock(return_value=uow)
        uow.__aexit__ = AsyncMock(return_value=None)
        uow.session = Mock()
        uow.collect = Mock()
        uow.commit_audit_events = AsyncMock()
        return uow

    @pytest.fixture
    def mock_jwt_service(self):
        """Create a mock JWT service."""
        service = Mock()
        service.create_access_token = Mock(return_value="access_token_123")
        service.create_refresh_token = Mock(return_value="refresh_token_123")
        return service

    @pytest.fixture
    def mock_password_service(self):
        """Create a mock password service."""
        service = Mock()
        service.verify = Mock(return_value=True)
        return service

    @pytest.fixture
    def mock_settings(self):
        """Create a mock settings object."""
        settings = Mock()
        settings.JWT_ACCESS_TOKEN_EXPIRE_SECONDS = 3600
        settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS = 30
        return settings

    @pytest.fixture
    def mock_hybrid_auth_service(self):
        """Create a mock hybrid auth service."""
        return Mock()

    @pytest.fixture
    def login_use_case(
        self,
        mock_repository,
        mock_jwt_service,
        mock_unit_of_work,
        mock_password_service,
        mock_settings,
        mock_hybrid_auth_service,
    ):
        """Create LoginAdminUseCase instance with mocked dependencies."""
        return LoginAdminUseCase(
            repository=mock_repository,
            jwt_service=mock_jwt_service,
            unit_of_work=mock_unit_of_work,
            settings=mock_settings,
            password_service=mock_password_service,
            hybrid_auth_service=mock_hybrid_auth_service,
        )

    @pytest.fixture
    def sample_admin(self):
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

    @pytest.mark.asyncio
    async def test_login_success_with_email(
        self, login_use_case, mock_repository, sample_admin
    ):
        """Test successful login with email."""
        # Arrange
        login_dto = LoginAdminDTO(
            identifier="admin@example.com", password="TestPassword123"
        )

        mock_repository.verify_credentials.return_value = sample_admin
        # mock_repository.get_by_email.return_value = sample_admin (Deprecated)

        # Mock the patch method to return a new admin instance
        updated_admin = sample_admin
        mock_repository.update.return_value = updated_admin

        # Mock request context
        mock_request_context = Mock()
        mock_request_context.ip = "127.0.0.1"
        mock_request_context.user_agent = "test-agent"
        mock_request_context.device = None

        # Act
        with patch(
            "app.application.admin_users.use_cases.login.request_context_var"
        ) as mock_context_var:
            mock_context_var.get.return_value = mock_request_context
            result = await login_use_case.execute(login_dto)

        # Assert
        assert isinstance(result, AdminLoginResponseDTO)
        assert result.access_token == "access_token_123"
        assert result.refresh_token == "refresh_token_123"
        assert result.token_type == "Bearer"
        assert result.id == 1
        assert result.email == "admin@example.com"
        assert result.name == "Admin User"

        # Verify interactions
        mock_repository.verify_credentials.assert_called_once()
        # mock_repository.get_by_email.assert_called_once()
        # login_use_case._password_service.verify.assert_called_once() (handled by verify_credentials)
        mock_repository.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_login_success_with_username(
        self, login_use_case, mock_repository, sample_admin
    ):
        """Test successful login with username."""
        # Arrange
        login_dto = LoginAdminDTO(identifier="adminuser", password="TestPassword123")

        mock_repository.verify_credentials.return_value = sample_admin
        # mock_repository.get_by_username.return_value = sample_admin
        mock_repository.update.return_value = sample_admin

        # Mock request context
        mock_request_context = Mock()
        mock_request_context.ip = "127.0.0.1"
        mock_request_context.user_agent = "test-agent"
        mock_request_context.device = None

        # Act
        with patch(
            "app.application.admin_users.use_cases.login.request_context_var"
        ) as mock_context_var:
            mock_context_var.get.return_value = mock_request_context
            result = await login_use_case.execute(login_dto)

        # Assert
        assert isinstance(result, AdminLoginResponseDTO)
        assert result.access_token == "access_token_123"
        assert result.refresh_token == "refresh_token_123"
        assert result.username == "adminuser"

        # Verify interactions
        mock_repository.verify_credentials.assert_called_once()
        # mock_repository.get_by_username.assert_called_once()

    @pytest.mark.asyncio
    async def test_login_missing_credentials(self, login_use_case):
        """Test login with invalid identifier (too short)."""
        # Act & Assert
        with pytest.raises(Exception):  # Pydantic ValidationError
            login_dto = LoginAdminDTO(identifier="ab", password="TestPassword123")

    @pytest.mark.asyncio
    async def test_login_admin_not_found(
        self, login_use_case, mock_repository, mock_unit_of_work
    ):
        """Test login with non-existent admin."""
        # Arrange
        login_dto = LoginAdminDTO(
            identifier="nonexistent@example.com", password="TestPassword123"
        )

        mock_repository.verify_credentials.return_value = None
        # mock_repository.get_by_email.return_value = None
        # mock_repository.get_by_username.return_value = None

        # Mock request context
        mock_request_context = Mock()
        mock_request_context.ip = "127.0.0.1"
        mock_request_context.user_agent = "test-agent"

        # Act & Assert
        with pytest.raises(
            InvalidAdminCredentialsError, match="Invalid email or password"
        ):
            with patch(
                "app.application.admin_users.use_cases.login.request_context_var"
            ) as mock_context_var:
                mock_context_var.get.return_value = mock_request_context
                await login_use_case.execute(login_dto)

        # Verify audit events are collected and committed
        mock_unit_of_work.collect.assert_called_once()
        mock_unit_of_work.commit_audit_events.assert_called_once()

    @pytest.mark.asyncio
    async def test_login_admin_inactive(
        self, login_use_case, mock_repository, mock_unit_of_work, sample_admin
    ):
        """Test login with inactive admin account."""
        # Arrange
        login_dto = LoginAdminDTO(
            identifier="admin@example.com", password="TestPassword123"
        )

        # Create inactive admin (since sample_admin is frozen)
        inactive_admin = AdminUser(
            id=sample_admin.id,
            email=sample_admin.email,
            username=sample_admin.username,
            password=sample_admin.password,
            name=sample_admin.name,
            role=sample_admin.role,
            is_active=False,  # Set to inactive
            created_at=sample_admin.created_at,
            updated_at=sample_admin.updated_at,
        )

        mock_repository.verify_credentials.return_value = inactive_admin
        # mock_repository.get_by_email.return_value = inactive_admin

        # Mock request context
        mock_request_context = Mock()
        mock_request_context.ip = "127.0.0.1"
        mock_request_context.user_agent = "test-agent"

        # Act & Assert
        with pytest.raises(AdminInactiveError, match=r"Admin \d+ is inactive"):
            with patch(
                "app.application.admin_users.use_cases.login.request_context_var"
            ) as mock_context_var:
                mock_context_var.get.return_value = mock_request_context
                await login_use_case.execute(login_dto)

        # Verify audit events are collected and committed
        mock_unit_of_work.collect.assert_called_once()
        mock_unit_of_work.commit_audit_events.assert_called_once()

    @pytest.mark.asyncio
    async def test_login_invalid_password(
        self, login_use_case, mock_repository, mock_unit_of_work, sample_admin
    ):
        """Test login with incorrect password."""
        # Arrange
        login_dto = LoginAdminDTO(
            identifier="admin@example.com", password="WrongPassword123"
        )

        # Simulate verify_credentials returning None on invalid password (assumed behavior of repo)
        # OR if verify_credentials checks password, it might return None if invalid.
        # But if the use case calls verify_credentials passing password, then repo does the check.
        mock_repository.verify_credentials.return_value = None

        # mock_repository.get_by_email.return_value = sample_admin
        # login_use_case._password_service.verify.return_value = False

        # Mock request context
        mock_request_context = Mock()
        mock_request_context.ip = "127.0.0.1"
        mock_request_context.user_agent = "test-agent"

        # Act & Assert
        with pytest.raises(
            InvalidAdminCredentialsError, match="Invalid email or password"
        ):
            with patch(
                "app.application.admin_users.use_cases.login.request_context_var"
            ) as mock_context_var:
                mock_context_var.get.return_value = mock_request_context
                await login_use_case.execute(login_dto)

        # Verify audit events are collected and committed
        mock_unit_of_work.collect.assert_called_once()
        mock_unit_of_work.commit_audit_events.assert_called_once()

        # Verify password was checked
        # login_use_case._password_service.verify.assert_called_once()
        mock_repository.verify_credentials.assert_called_once()

    @pytest.mark.asyncio
    async def test_login_updates_last_login_time(
        self, login_use_case, mock_repository, sample_admin
    ):
        """Test that login updates the last_login_at timestamp."""
        # Arrange
        login_dto = LoginAdminDTO(
            identifier="admin@example.com", password="TestPassword123"
        )

        mock_repository.verify_credentials.return_value = sample_admin
        # mock_repository.get_by_email.return_value = sample_admin
        mock_repository.update.return_value = sample_admin

        # Mock request context
        mock_request_context = Mock()
        mock_request_context.ip = "127.0.0.1"
        mock_request_context.user_agent = "test-agent"
        mock_request_context.device = None

        # Act
        with patch(
            "app.application.admin_users.use_cases.login.request_context_var"
        ) as mock_context_var:
            mock_context_var.get.return_value = mock_request_context
            await login_use_case.execute(login_dto)

        # Assert
        mock_repository.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_login_generates_tokens(
        self, login_use_case, mock_repository, sample_admin
    ):
        """Test that login generates access and refresh tokens."""
        # Arrange
        login_dto = LoginAdminDTO(
            identifier="admin@example.com", password="TestPassword123"
        )

        mock_repository.verify_credentials.return_value = sample_admin
        # mock_repository.get_by_email.return_value = sample_admin
        mock_repository.update.return_value = sample_admin

        # Mock request context
        mock_request_context = Mock()
        mock_request_context.ip = "127.0.0.1"
        mock_request_context.user_agent = "test-agent"
        mock_request_context.device = None

        # Act
        with patch(
            "app.application.admin_users.use_cases.login.request_context_var"
        ) as mock_context_var:
            mock_context_var.get.return_value = mock_request_context
            result = await login_use_case.execute(login_dto)

        # Assert
        login_use_case._jwt_service.create_access_token.assert_called_once()
        login_use_case._jwt_service.create_refresh_token.assert_called_once()
        assert result.access_token == "access_token_123"
        assert result.refresh_token == "refresh_token_123"
