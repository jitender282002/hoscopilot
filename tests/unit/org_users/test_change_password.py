"""Unit tests for org users change password functionality."""

from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock, MagicMock, ANY

import pytest

from app.application.org_users.dto.request.auth import ChangeOrgUserPasswordDTO
from app.application.org_users.dto.response.org_user_response import (
    ChangePasswordResponseDTO,
)
from app.application.org_users.use_cases.change_password import ChangePasswordUseCase
from app.domain.enums import OrgUserPermissionEnum
from app.domain.enums.audit import AuditTargetTypeEnum
from app.domain.org_users.entities import OrgUser
from app.domain.org_users.exceptions import (
    OrgUserNotFoundError,
    OrgUserInactiveError,
    InvalidOrgUserCredentialsError,
)
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.domain.shared.value_objects.username import Username


class TestChangePasswordUseCase:
    """Test cases for ChangePasswordUseCase."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        return AsyncMock()

    @pytest.fixture
    def mock_unit_of_work(self):
        """Create a mock unit of work."""
        uow = Mock()
        uow.__aenter__ = AsyncMock(return_value=uow)
        uow.__aexit__ = AsyncMock(return_value=None)
        uow.session = Mock()
        uow.collect = Mock()
        uow.commit = AsyncMock()
        uow.commit_audit_events = AsyncMock()
        return uow

    @pytest.fixture
    def mock_password_service(self):
        """Create a mock password service."""
        service = Mock()
        service.verify = Mock(return_value=True)
        service.hash = Mock(return_value="hashed_new_password")
        return service

    @pytest.fixture
    def mock_logger(self):
        """Create a mock logger."""
        return Mock()

    @pytest.fixture
    def mock_email_service(self):
        """Create a mock email service."""
        service = Mock()
        service.send_password_change_notification = AsyncMock(
            return_value=Mock(success=True, message_id="user-12345")
        )
        return service

    @pytest.fixture
    def change_password_use_case(
        self,
        mock_repository,
        mock_unit_of_work,
        mock_password_service,
        mock_email_service,
        mock_logger,
    ):
        """Create ChangePasswordUseCase instance with mocked dependencies."""
        return ChangePasswordUseCase(
            repository=mock_repository,
            unit_of_work=mock_unit_of_work,
            password_service=mock_password_service,
            email_service=mock_email_service,
            logger=MagicMock(),
            audit_logger=AsyncMock(),
        )

    @pytest.fixture
    def sample_user(self):
        """Create a sample org user mock."""
        user = MagicMock(spec=OrgUser)
        user.id = 1
        user.email = Email("test@example.com")
        user.username = Username("testuser")
        user.password = HashedPassword(
            "$argon2id$v=19$m=65536,t=3,p=4$hashed_old_password"
        )
        user.name = "Test User"
        user.organization_id = 1
        user.role = AuditTargetTypeEnum.ORG_USER
        user.permissions = [OrgUserPermissionEnum.USERS_VIEW]
        user.is_active = True
        user.created_at = datetime.now(timezone.utc)
        user.updated_at = datetime.now(timezone.utc)

        # Setup change_password to return self and an event by default
        event = Mock()
        event.timestamp = datetime.now(timezone.utc)
        event.occurred_at = datetime.now(timezone.utc)
        user.change_password.return_value = (user, event)

        return user

    @pytest.mark.asyncio
    async def test_change_password_success(
        self, change_password_use_case, mock_repository, mock_unit_of_work, sample_user
    ):
        """Test successful password change."""
        # Arrange
        password_dto = ChangeOrgUserPasswordDTO(
            current_password="old_password",
            new_password="NewSecurePassword123!",
            confirm_password="NewSecurePassword123!",
        )

        mock_repository.get_by_id.return_value = sample_user
        mock_repository.update.return_value = sample_user

        # Mock domain method
        updated_user = sample_user
        event = Mock()
        event.occurred_at = datetime.now(timezone.utc)
        sample_user.change_password = Mock(return_value=(updated_user, event))

        # Act
        result = await change_password_use_case.execute(1, password_dto)

        # Assert
        assert isinstance(result, ChangePasswordResponseDTO)
        assert result.success is True
        assert result.message == "Password changed successfully"
        assert result.user_id == 1
        assert result.timestamp is not None

        # Verify interactions
        mock_repository.get_by_id.assert_called_once_with(1)
        change_password_use_case._password_service.verify.assert_called_once_with(
            "old_password", "$argon2id$v=19$m=65536,t=3,p=4$hashed_old_password"
        )
        change_password_use_case._password_service.hash.assert_called_once_with(
            "NewSecurePassword123!"
        )
        sample_user.change_password.assert_called_once_with(
            "hashed_new_password", actor_id=1
        )
        mock_repository.update.assert_called_once_with(updated_user)
        mock_unit_of_work.collect.assert_called_once_with([event])

    @pytest.mark.asyncio
    async def test_change_password_user_not_found(
        self, change_password_use_case, mock_repository, mock_unit_of_work
    ):
        """Test password change with non-existent user."""
        # Arrange
        password_dto = ChangeOrgUserPasswordDTO(
            current_password="old_password",
            new_password="NewSecurePassword123!",
            confirm_password="NewSecurePassword123!",
        )

        mock_repository.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(OrgUserNotFoundError) as exc_info:
            await change_password_use_case.execute(999, password_dto)

        assert exc_info.value.meta["user_id"] == 999
        mock_repository.get_by_id.assert_called_once_with(999)

    @pytest.mark.asyncio
    async def test_change_password_user_inactive(
        self, change_password_use_case, mock_repository, mock_unit_of_work, sample_user
    ):
        """Test password change with inactive user."""
        # Arrange
        password_dto = ChangeOrgUserPasswordDTO(
            current_password="old_password",
            new_password="NewSecurePassword123!",
            confirm_password="NewSecurePassword123!",
        )

        sample_user.is_active = False
        mock_repository.get_by_id.return_value = sample_user

        # Act & Assert
        with pytest.raises(OrgUserInactiveError) as exc_info:
            await change_password_use_case.execute(1, password_dto)

        assert "User 1 is inactive" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_change_password_invalid_current_password(
        self, change_password_use_case, mock_repository, mock_unit_of_work, sample_user
    ):
        """Test password change with incorrect current password."""
        # Arrange
        password_dto = ChangeOrgUserPasswordDTO(
            current_password="wrong_password",
            new_password="NewSecurePassword123!",
            confirm_password="NewSecurePassword123!",
        )

        mock_repository.get_by_id.return_value = sample_user
        change_password_use_case._password_service.verify.return_value = False

        # Act & Assert
        with pytest.raises(InvalidOrgUserCredentialsError) as exc_info:
            await change_password_use_case.execute(1, password_dto)

        assert "Current password is incorrect" in str(exc_info.value)
        change_password_use_case._password_service.verify.assert_called_once_with(
            "wrong_password", "$argon2id$v=19$m=65536,t=3,p=4$hashed_old_password"
        )

    @pytest.mark.asyncio
    async def test_change_password_logging(
        self, change_password_use_case, mock_repository, mock_unit_of_work, sample_user
    ):
        """Test that password change attempts are logged properly."""
        # Arrange
        password_dto = ChangeOrgUserPasswordDTO(
            current_password="old_password",
            new_password="NewSecurePassword123!",
            confirm_password="NewSecurePassword123!",
        )

        mock_repository.get_by_id.return_value = sample_user
        mock_repository.update.return_value = sample_user

        # Mock domain method
        updated_user = sample_user
        event = Mock()
        event.occurred_at = datetime.now(timezone.utc)
        sample_user.change_password = Mock(return_value=(updated_user, event))

        # Act
        await change_password_use_case.execute(1, password_dto)

        # Assert logging calls
        change_password_use_case._logger.info.assert_any_call(
            "Password change attempt initiated",
            extra={"user_id": 1, "ip_address": "unknown", "trace_id": ANY},
        )
        change_password_use_case._logger.info.assert_any_call(
            "Password changed successfully",
            extra={"user_id": 1, "ip_address": "unknown", "trace_id": ANY},
        )

    @pytest.mark.asyncio
    async def test_change_password_logging_on_failure(
        self, change_password_use_case, mock_repository, mock_unit_of_work
    ):
        """Test that failed password change attempts are logged properly."""
        # Arrange
        password_dto = ChangeOrgUserPasswordDTO(
            current_password="old_password",
            new_password="NewSecurePassword123!",
            confirm_password="NewSecurePassword123!",
        )

        mock_repository.get_by_id.return_value = None

        # Act
        with pytest.raises(OrgUserNotFoundError):
            await change_password_use_case.execute(999, password_dto)

        # Assert logging calls
        change_password_use_case._logger.info.assert_called_once_with(
            "Password change attempt initiated",
            extra={"user_id": 999, "ip_address": "unknown", "trace_id": ANY},
        )
        change_password_use_case._logger.warning.assert_called_once_with(
            "Password change failed - user not found",
            extra={"user_id": 999, "ip_address": "unknown"},
        )
