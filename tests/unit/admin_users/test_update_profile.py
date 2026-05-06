"""Unit tests for admin profile update functionality."""

from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock

import pytest

from app.application.admin_users.dto.request.update import UpdateAdminDTO
from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.application.admin_users.use_cases.update_user_profile import UpdateAdminUseCase
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.exceptions import (
    AdminNotFoundError,
    AdminUserAlreadyExists,
    AdminPermissionDeniedError,
)
from app.domain.enums import AdminRoleEnum
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.domain.shared.value_objects.username import Username


class TestUpdateAdminUseCase:
    """Test cases for UpdateAdminUseCase."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        repo = Mock()
        repo.get_by_id = AsyncMock()
        repo.get_by_email = AsyncMock()
        repo.get_by_username = AsyncMock()
        repo.update = AsyncMock()
        return repo

    @pytest.fixture
    def mock_unit_of_work(self):
        """Create a mock unit of work."""
        uow = Mock()
        uow.__aenter__ = AsyncMock(return_value=uow)
        uow.__aexit__ = AsyncMock(return_value=None)
        uow.commit = AsyncMock()
        return uow

    @pytest.fixture
    def mock_logger(self):
        """Create a mock logger."""
        return Mock()

    @pytest.fixture
    def update_admin_use_case(self, mock_repository, mock_unit_of_work, mock_logger):
        """Create UpdateAdminUseCase instance with mocked dependencies."""
        return UpdateAdminUseCase(
            repository=mock_repository,
            unit_of_work=mock_unit_of_work,
            logger=mock_logger,
            audit_logger=AsyncMock(),
            security_logger=AsyncMock(),
        )

    @pytest.fixture
    def sample_admin(self):
        """Create a sample admin user mock."""
        admin = Mock(spec=AdminUser)
        admin.id = 1
        admin.email = Email("admin@example.com")
        admin.username = Username("adminuser")
        admin.password = HashedPassword(
            "$argon2id$v=19$m=194560,t=4,p=8$fQ+hVEpJSQnhnJNyjpEyhg$t8U0TQzoTk5RngM/GrFF6juUx2s9GW2TGgji1EhgQTc"
        )
        admin.name = "Admin User"
        admin.role = AdminRoleEnum.ADMIN
        admin.is_active = True
        admin.created_at = datetime.now(timezone.utc)
        admin.updated_at = datetime.now(timezone.utc)

        # Initialize optional fields
        admin.last_login_at = None
        admin.deleted_at = None
        admin.deleted_by_admin_id = None
        admin.restored_at = None
        admin.created_by = None
        admin.updated_by = None

        # Mock methods
        admin.patch = Mock(return_value=admin)

        return admin

    @pytest.mark.asyncio
    async def test_update_admin_success(
        self, update_admin_use_case, mock_repository, sample_admin
    ):
        """Test successful admin profile update."""
        # Arrange
        update_dto = UpdateAdminDTO(
            name="Updated Admin Name",
            email="newemail@example.com",
        )

        mock_repository.get_by_id.return_value = sample_admin
        mock_repository.get_by_email.return_value = None  # No conflict

        # Mock the patch method
        updated_admin = sample_admin
        sample_admin.patch = Mock(return_value=updated_admin)
        mock_repository.update.return_value = updated_admin

        # Act
        result = await update_admin_use_case.execute(
            admin_id=1, dto=update_dto, updated_by=sample_admin
        )

        # Assert
        assert isinstance(result, AdminResponseDTO)
        assert result.id == 1

        # Verify interactions
        mock_repository.get_by_id.assert_called_once_with(1)
        mock_repository.get_by_email.assert_called_once_with("newemail@example.com")
        mock_repository.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_admin_not_found(self, update_admin_use_case, mock_repository):
        """Test update when admin doesn't exist."""
        # Arrange
        update_dto = UpdateAdminDTO(name="Updated Name")
        mock_repository.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(AdminNotFoundError):
            await update_admin_use_case.execute(
                admin_id=999, dto=update_dto, updated_by=None
            )

        mock_repository.get_by_id.assert_called_once_with(999)

    @pytest.mark.asyncio
    async def test_update_admin_email_conflict(
        self, update_admin_use_case, mock_repository, sample_admin
    ):
        """Test update with email that already exists."""
        # Arrange
        update_dto = UpdateAdminDTO(email="existing@example.com")

        mock_repository.get_by_id.return_value = sample_admin

        # Mock another admin with the same email
        existing_admin = AdminUser(
            id=2,
            email=Email("existing@example.com"),
            username=Username("existinguser"),
            password=HashedPassword(
                "$argon2id$v=19$m=194560,t=4,p=8$fQ+hVEpJSQnhnJNyjpEyhg$t8U0TQzoTk5RngM/GrFF6juUx2s9GW2TGgji1EhgQTc"
            ),
            name="Existing User",
            role=AdminRoleEnum.ADMIN,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        mock_repository.get_by_email.return_value = existing_admin

        # Act & Assert
        with pytest.raises(AdminUserAlreadyExists):
            await update_admin_use_case.execute(
                admin_id=1, dto=update_dto, updated_by=sample_admin
            )

    @pytest.mark.asyncio
    async def test_update_admin_username_conflict(
        self, update_admin_use_case, mock_repository, sample_admin
    ):
        """Test update with username that already exists."""
        # Arrange
        update_dto = UpdateAdminDTO(username="existinguser")

        mock_repository.get_by_id.return_value = sample_admin
        mock_repository.get_by_email.return_value = None

        # Mock another admin with the same username
        existing_admin = AdminUser(
            id=2,
            email=Email("other@example.com"),
            username=Username("existinguser"),
            password=HashedPassword(
                "$argon2id$v=19$m=194560,t=4,p=8$fQ+hVEpJSQnhnJNyjpEyhg$t8U0TQzoTk5RngM/GrFF6juUx2s9GW2TGgji1EhgQTc"
            ),
            name="Existing User",
            role=AdminRoleEnum.ADMIN,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        mock_repository.get_by_username.return_value = existing_admin

        # Act & Assert
        with pytest.raises(AdminUserAlreadyExists):
            await update_admin_use_case.execute(
                admin_id=1, dto=update_dto, updated_by=sample_admin
            )

    @pytest.mark.asyncio
    async def test_update_admin_permission_denied(
        self, update_admin_use_case, mock_repository, sample_admin
    ):
        """Test update with insufficient permissions."""
        # Arrange
        update_dto = UpdateAdminDTO(name="Updated Name")

        # Create another admin trying to update someone else
        other_admin = AdminUser(
            id=2,
            email=Email("other@example.com"),
            username=Username("otheruser"),
            password=HashedPassword(
                "$argon2id$v=19$m=194560,t=4,p=8$fQ+hVEpJSQnhnJNyjpEyhg$t8U0TQzoTk5RngM/GrFF6juUx2s9GW2TGgji1EhgQTc"
            ),
            name="Other Admin",
            role=AdminRoleEnum.ADMIN,  # Not SUPERADMIN
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        mock_repository.get_by_id.return_value = sample_admin

        # Act & Assert
        with pytest.raises(AdminPermissionDeniedError):
            await update_admin_use_case.execute(
                admin_id=1, dto=update_dto, updated_by=other_admin
            )

    @pytest.mark.asyncio
    async def test_update_admin_self_update(
        self, update_admin_use_case, mock_repository, sample_admin
    ):
        """Test admin updating their own profile."""
        # Arrange
        update_dto = UpdateAdminDTO(name="Updated Name")

        mock_repository.get_by_id.return_value = sample_admin

        # Mock the patch method
        updated_admin = sample_admin
        sample_admin.patch = Mock(return_value=updated_admin)
        mock_repository.update.return_value = updated_admin

        # Act
        result = await update_admin_use_case.execute(
            admin_id=1, dto=update_dto, updated_by=sample_admin
        )

        # Assert
        assert isinstance(result, AdminResponseDTO)
        assert result.id == 1

    @pytest.mark.asyncio
    async def test_update_admin_partial_update(
        self, update_admin_use_case, mock_repository, sample_admin
    ):
        """Test partial update (only some fields)."""
        # Arrange
        update_dto = UpdateAdminDTO(name="Updated Name Only")

        mock_repository.get_by_id.return_value = sample_admin

        # Mock the patch method
        updated_admin = sample_admin
        sample_admin.patch = Mock(return_value=updated_admin)
        mock_repository.update.return_value = updated_admin

        # Act
        result = await update_admin_use_case.execute(
            admin_id=1, dto=update_dto, updated_by=sample_admin
        )

        # Assert
        assert isinstance(result, AdminResponseDTO)
        # Verify only name was in the update
        sample_admin.patch.assert_called_once()
        call_kwargs = sample_admin.patch.call_args[1]
        assert "name" in call_kwargs
        assert call_kwargs["name"] == "Updated Name Only"
