"""Unit tests for admin password reset functionality with unified password service."""

from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, AsyncMock
from uuid import uuid4

import pytest

from app.application.admin_users.dto.request.auth import (
    RequestPasswordResetDTO,
    ResetPasswordDTO,
)
from app.application.admin_users.use_cases.request_password_reset import (
    RequestPasswordResetUseCase,
)
from app.application.admin_users.use_cases.reset_password import ResetPasswordUseCase
from app.core.config import Settings
from app.core.exceptions import AppException
from app.domain.admin_users.entities import AdminUser
from app.domain.auth.models.password_reset import PasswordResetToken, UserType
from app.domain.enums import AdminRoleEnum
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.domain.shared.value_objects.username import Username


class TestRequestPasswordResetUseCase:
    """Test cases for RequestPasswordResetUseCase."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        repo = Mock()
        repo.get_by_email = AsyncMock()
        repo.get_by_id = AsyncMock()
        repo.update = AsyncMock()
        return repo

    @pytest.fixture
    def mock_password_service(self):
        """Create a mock password service."""
        service = Mock()

        # Create a sample token for testing (note: create_reset_token returns tuple)
        test_token = PasswordResetToken(
            id=1,  # Use int instead of UUID
            user_type=UserType.ADMIN,
            user_id=1,
            email="admin@example.com",
            token_hash="hashed_token",
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
            created_at=datetime.now(timezone.utc),
            used_at=None,
        )

        # create_reset_token returns (plain_token, token_record)
        service.create_reset_token = AsyncMock(
            return_value=(
                "test_token_1234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890",
                test_token,
            )
        )
        service.validate_reset_token = AsyncMock(return_value=test_token)
        service.reset_password = AsyncMock()
        return service

    @pytest.fixture
    def mock_email_service(self):
        """Create a mock email service."""
        service = Mock()
        service.send_password_reset_email = AsyncMock()
        return service

    @pytest.fixture
    def mock_unit_of_work(self):
        """Create a mock unit of work."""
        uow = Mock()
        uow.__aenter__ = AsyncMock(return_value=uow)
        uow.__aexit__ = AsyncMock(return_value=None)
        uow.commit = AsyncMock()
        uow.collect = Mock()  # Add collect method for event collection
        return uow

    @pytest.fixture
    def mock_settings(self):
        """Create a mock settings object."""
        settings = Mock(spec=Settings)
        settings.EMAIL_RESET_TOKEN_EXPIRE_MINUTES = 60
        settings.FRONTEND_URL = "http://localhost:3000"
        settings.DEBUG = True
        return settings

    @pytest.fixture
    def request_password_reset_use_case(
        self,
        mock_repository,
        mock_password_service,
        mock_email_service,
        mock_unit_of_work,
        mock_settings,
    ):
        """Create RequestPasswordResetUseCase instance with mocked dependencies."""
        mock_logger = Mock()
        mock_audit_logger = Mock()
        mock_audit_logger.log_event = AsyncMock()

        return RequestPasswordResetUseCase(
            repository=mock_repository,
            password_service=mock_password_service,
            email_service=mock_email_service,
            unit_of_work=mock_unit_of_work,
            settings=mock_settings,
            logger=mock_logger,
            audit_logger=mock_audit_logger,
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
            role=AdminRoleEnum.ADMIN,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

    @pytest.mark.asyncio
    async def test_request_password_reset_success(
        self,
        request_password_reset_use_case,
        mock_repository,
        mock_password_service,
        mock_email_service,
        sample_admin,
    ):
        """Test successful password reset request."""
        # Arrange
        mock_repository.get_by_email.return_value = sample_admin

        # Act
        dto = RequestPasswordResetDTO(email="admin@example.com")
        reset_base_url = "http://example.com/reset"
        result = await request_password_reset_use_case.execute(dto, reset_base_url)

        # Assert
        mock_repository.get_by_email.assert_called_once_with(
            "admin@example.com"
        )  # Use case passes string
        mock_password_service.create_reset_token.assert_called_once_with(
            user_type=UserType.ADMIN,
            user_id=1,
            email=sample_admin.email,  # This is an Email VO
        )
        mock_email_service.send_password_reset_email.assert_called_once()
        assert "message" in result
        assert (
            result["message"]
            == "If an account with that email exists, a password reset link has been sent."
        )

    @pytest.mark.asyncio
    async def test_request_password_reset_user_not_found(
        self, request_password_reset_use_case, mock_repository, mock_email_service
    ):
        """Test password reset request for non-existent user (should still return success for security)."""
        # Arrange
        mock_repository.get_by_email.return_value = None

        # Act
        dto = RequestPasswordResetDTO(email="nonexistent@example.com")
        reset_base_url = "http://example.com/reset"
        result = await request_password_reset_use_case.execute(dto, reset_base_url)

        # Assert
        assert "message" in result
        assert (
            result["message"]
            == "If an account with that email exists, a password reset link has been sent."
        )
        mock_email_service.send_password_reset_email.assert_not_called()


class TestResetPasswordUseCase:
    """Test cases for ResetPasswordUseCase."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        repo = Mock()
        repo.get_by_id = AsyncMock()
        repo.update = AsyncMock()
        return repo

    @pytest.fixture
    def mock_password_service(self):
        """Create a mock password service."""
        service = Mock()

        # Create a mock token data object
        token_data = Mock()
        token_data.user_id = 1
        token_data.id = uuid4()

        service.validate_reset_token = AsyncMock(return_value=token_data)
        service.reset_password = AsyncMock(return_value=True)
        return service

    @pytest.fixture
    def mock_unit_of_work(self):
        """Create a mock unit of work."""
        uow = Mock()
        uow.__aenter__ = AsyncMock(return_value=uow)
        uow.__aexit__ = AsyncMock(return_value=None)
        uow.commit = AsyncMock()
        uow.collect = Mock()  # Add collect method for event collection
        return uow

    @pytest.fixture
    def mock_settings(self):
        """Create a mock settings object."""
        settings = Mock(spec=Settings)
        settings.DEBUG = True
        return settings

    @pytest.fixture
    def reset_password_use_case(
        self,
        mock_repository,
        mock_password_service,
        mock_unit_of_work,
        mock_settings,
    ):
        """Create ResetPasswordUseCase instance with mocked dependencies."""
        mock_logger = Mock()
        mock_audit_logger = Mock()
        mock_audit_logger.log_event = AsyncMock()

        return ResetPasswordUseCase(
            repository=mock_repository,
            password_service=mock_password_service,
            unit_of_work=mock_unit_of_work,
            settings=mock_settings,
            logger=mock_logger,
            audit_logger=mock_audit_logger,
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
            role=AdminRoleEnum.ADMIN,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

    @pytest.mark.asyncio
    async def test_reset_password_success(
        self,
        reset_password_use_case,
        mock_repository,
        mock_password_service,
        sample_admin,
    ):
        """Test successful password reset."""
        # Arrange
        mock_repository.get_by_id.return_value = sample_admin

        # Act
        dto = ResetPasswordDTO(
            token="valid_token_1234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890",
            new_password="NewSecure123!",
            confirm_password="NewSecure123!",
        )
        result = await reset_password_use_case.execute(dto)

        # Assert
        mock_password_service.validate_reset_token.assert_called_once_with(dto.token)
        mock_password_service.reset_password.assert_called_once()
        assert (
            result.email == "admin@example.com"
        )  # AdminResponseDTO should have email as string

    @pytest.mark.asyncio
    async def test_reset_password_invalid_token(
        self,
        reset_password_use_case,
        mock_password_service,
    ):
        """Test password reset with invalid token."""
        # Arrange
        mock_password_service.validate_reset_token.side_effect = AppException(
            status_code=400, detail="Invalid or expired token", code="INVALID_TOKEN"
        )

        # Act & Assert
        dto = ResetPasswordDTO(
            token="invalid_token_1234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890",
            new_password="NewSecure123!",
            confirm_password="NewSecure123!",
        )

        with pytest.raises(AppException) as exc_info:
            await reset_password_use_case.execute(dto)

        assert exc_info.value.status_code == 400
        assert "Invalid or expired token" in str(exc_info.value.detail)
        mock_password_service.reset_password.assert_not_called()
