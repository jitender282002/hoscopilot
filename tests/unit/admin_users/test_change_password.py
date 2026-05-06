"""Unit tests for admin users change password functionality."""

from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock, MagicMock, ANY

import pytest

from app.application.admin_users.dto.request.auth import ChangePasswordDTO
from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.application.admin_users.use_cases.change_user_password import (
    ChangePasswordUseCase,
)
from app.domain.admin_users.entities import AdminUser
from app.domain.enums import AdminRoleEnum
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.domain.shared.value_objects.username import Username
from app.core.exceptions import BadRequestException


class TestChangePasswordUseCase:
    """Test cases for ChangePasswordUseCase."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        repo = Mock()
        repo.get_by_id = AsyncMock()
        repo.update = AsyncMock()
        return repo

    @pytest.fixture
    def mock_unit_of_work(self):
        """Create a mock unit of work."""
        uow = Mock()
        uow.__aenter__ = AsyncMock(return_value=uow)
        uow.__aexit__ = AsyncMock(return_value=None)
        uow.commit = AsyncMock()
        uow.collect = Mock()
        return uow

    @pytest.fixture
    def mock_password_service(self):
        """Create a mock password service."""
        service = Mock()
        service.verify = Mock(return_value=True)
        service.hash = Mock(return_value="hashed_new_password")
        return service

    @pytest.fixture
    def change_password_use_case(
        self, mock_repository, mock_unit_of_work, mock_password_service
    ):
        """Create ChangePasswordUseCase instance with mocked dependencies."""
        return ChangePasswordUseCase(
            repository=mock_repository,
            unit_of_work=mock_unit_of_work,
            password_service=mock_password_service,
            logger=Mock(),
            audit_logger=AsyncMock(),
        )

    @pytest.fixture
    def sample_admin(self):
        """Create a sample admin user mock."""
        admin = MagicMock(spec=AdminUser)
        admin.id = 1
        admin.email = Email("admin@example.com")
        admin.username = Username("adminuser")
        admin.password = MagicMock(spec=HashedPassword)
        admin.password.value = "$argon2id$v=19$m=194560,t=4,p=8$fQ+hVEpJSQnhnJNyjpEyhg$t8U0TQzoTk5RngM/GrFF6juUx2s9GW2TGgji1EhgQTc"
        admin.name = "Admin User"
        admin.role = AdminRoleEnum.ADMIN
        admin.is_active = True
        admin.created_at = datetime.now(timezone.utc)
        admin.updated_at = datetime.now(timezone.utc)
        admin.last_login_at = None
        return admin

    @pytest.mark.asyncio
    async def test_change_password_success(
        self, change_password_use_case, mock_repository, mock_unit_of_work, sample_admin
    ):
        """Test successful password change."""
        # Arrange
        password_dto = ChangePasswordDTO(
            current_password="OldPassword123",
            new_password="NewSecurePassword456!!",
            confirm_password="NewSecurePassword456!!",
        )

        mock_repository.get_by_id.return_value = sample_admin
        mock_repository.update.return_value = sample_admin

        # Mock domain method
        updated_admin = sample_admin
        event = Mock()
        event.timestamp = datetime.now(timezone.utc)
        sample_admin.change_password = Mock(return_value=(updated_admin, event))

        # First verification (current password) passes, second (new vs old) fails (is not same)
        change_password_use_case._password_service.verify.side_effect = [True, False]

        # Act
        result = await change_password_use_case.execute(
            admin_id=1, payload=password_dto, current_admin=sample_admin
        )

        # Assert
        assert isinstance(result, AdminResponseDTO)
        assert result.id == 1

        # Verify interactions
        mock_repository.get_by_id.assert_called_once_with(1)
        change_password_use_case._password_service.verify.assert_any_call(
            "OldPassword123",
            "$argon2id$v=19$m=194560,t=4,p=8$fQ+hVEpJSQnhnJNyjpEyhg$t8U0TQzoTk5RngM/GrFF6juUx2s9GW2TGgji1EhgQTc",
        )
        change_password_use_case._password_service.hash.assert_called_once_with(
            "NewSecurePassword456!!"
        )
        sample_admin.change_password.assert_called_once_with(
            "hashed_new_password", actor_id=1
        )
        mock_repository.update.assert_called_once_with(updated_admin)
        mock_unit_of_work.collect.assert_called_once_with([event])


    @pytest.mark.asyncio
    async def test_change_password_admin_not_found(
        self, change_password_use_case, mock_repository
    ):
        """Test password change with non-existent admin."""
        # Arrange
        password_dto = ChangePasswordDTO(
            current_password="OldPassword123",
            new_password="NewSecurePassword456!!",
            confirm_password="NewSecurePassword456!!",
        )

        mock_repository.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ValueError, match="Admin not found"):
            await change_password_use_case.execute(
                admin_id=999, payload=password_dto, current_admin=None
            )

        mock_repository.get_by_id.assert_called_once_with(999)

    @pytest.mark.asyncio
    async def test_change_password_invalid_current_password(
        self, change_password_use_case, mock_repository, sample_admin
    ):
        """Test password change with incorrect current password."""
        # Arrange
        password_dto = ChangePasswordDTO(
            current_password="WrongPassword123",
            new_password="NewSecurePassword456!!",
            confirm_password="NewSecurePassword456!!",
        )

        mock_repository.get_by_id.return_value = sample_admin
        change_password_use_case._password_service.verify.return_value = False

        # Act & Assert
        with pytest.raises(BadRequestException, match="Current password is incorrect"):
            await change_password_use_case.execute(
                admin_id=1, payload=password_dto, current_admin=sample_admin
            )

        change_password_use_case._password_service.verify.assert_called_once_with(
            "WrongPassword123",
            "$argon2id$v=19$m=194560,t=4,p=8$fQ+hVEpJSQnhnJNyjpEyhg$t8U0TQzoTk5RngM/GrFF6juUx2s9GW2TGgji1EhgQTc",
        )

    @pytest.mark.asyncio
    async def test_change_password_same_as_old(
        self, change_password_use_case, mock_repository, sample_admin
    ):
        """Test password change with new password same as old."""
        # Arrange
        password_dto = ChangePasswordDTO(
            current_password="OldPassword123",
            new_password="OldPassword123!", # Made strong but similar
            confirm_password="OldPassword123!",
        )

        mock_repository.get_by_id.return_value = sample_admin
        # First verify returns True for current password, 
        # But we manipulate the scenario. The logic checks if new_pass == old_pass hash check?
        # Actually logic is likely: 
        # 1. Verify current_password correct (True)
        # 2. Verify new_password matches old_password hash (True -> Error)
        
        change_password_use_case._password_service.verify.side_effect = [True, True]

        # Act & Assert
        with pytest.raises(BadRequestException, match="New password must be different from current password"):
            await change_password_use_case.execute(
                admin_id=1, payload=password_dto, current_admin=sample_admin
            )

    @pytest.mark.asyncio
    async def test_change_password_permission_denied(
        self, change_password_use_case, mock_repository, sample_admin
    ):
        """Test password change with insufficient permissions."""
        # Arrange
        password_dto = ChangePasswordDTO(
            current_password="OldPassword123",
            new_password="NewSecurePassword456!",
            confirm_password="NewSecurePassword456!",
        )

        # Create a different admin trying to change another admin's password
        other_admin = MagicMock(spec=AdminUser)
        other_admin.id = 2
        other_admin.email = Email("other@example.com")
        other_admin.username = Username("otheruser")
        other_admin.password = MagicMock(spec=HashedPassword)
        other_admin.password.value = "$argon2id$v=19$m=194560,t=4,p=8$fQ+hVEpJSQnhnJNyjpEyhg$t8U0TQzoTk5RngM/GrFF6juUx2s9GW2TGgji1EhgQTc"
        other_admin.name = "Other Admin"
        other_admin.role = AdminRoleEnum.ADMIN
        other_admin.is_active = True
        other_admin.created_at = datetime.now(timezone.utc)
        other_admin.updated_at = datetime.now(timezone.utc)

        mock_repository.get_by_id.return_value = sample_admin

        # Act & Assert
        with pytest.raises(
            PermissionError, match="You can only change your own password"
        ):
            await change_password_use_case.execute(
                admin_id=1, payload=password_dto, current_admin=other_admin
            )
