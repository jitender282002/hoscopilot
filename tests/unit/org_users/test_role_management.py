from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.org_users.dto.request.role_management import (
    UserRoleResponseDTO,
    UserRoleUpdateDTO,
)
from app.application.org_users.use_cases.get_user_role import GetUserRoleUseCase
from app.application.org_users.use_cases.set_user_role import SetUserRoleUseCase
from app.domain.enums import OrgUserRoleEnum
from app.domain.org_users.entities import OrgUser
from app.domain.org_users.exceptions import OrgUserNotFoundError
from app.domain.shared.value_objects.email import Email
from app.infrastructure.db import UnitOfWork


class TestGetUserRoleUseCase:
    """Test cases for GetUserRoleUseCase."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        return AsyncMock()

    @pytest.fixture
    def use_case(self, mock_repository):
        """Create use case with mock repository."""
        mock_uow = MagicMock(spec=UnitOfWork)
        mock_uow.session = AsyncMock()
        return GetUserRoleUseCase(
            repository=mock_repository,
            unit_of_work=mock_uow,
            logger=MagicMock(),
        )

    @pytest.fixture
    def sample_user(self):
        """Create a sample user for testing."""
        user = MagicMock(spec=OrgUser)
        user.id = 123
        user.name = "John Doe"
        user.email.value = "john.doe@example.com"
        user.role = OrgUserRoleEnum.ADMIN
        return user

    async def test_get_user_role_success(self, use_case, mock_repository, sample_user):
        """Test successful role retrieval."""
        # Arrange
        user_id = 123
        mock_repository.get_by_id.return_value = sample_user

        # Act
        result = await use_case.execute(user_id)

        # Assert
        assert isinstance(result, UserRoleResponseDTO)
        assert result.user_id == 123
        assert result.user_name == "John Doe"
        assert result.user_email == "john.doe@example.com"
        assert result.current_role == OrgUserRoleEnum.ADMIN
        assert result.previous_role is None
        mock_repository.get_by_id.assert_called_once_with(user_id)

    async def test_get_user_role_not_found(self, use_case, mock_repository):
        """Test role retrieval when user is not found."""
        # Arrange
        user_id = 999
        mock_repository.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(
            OrgUserNotFoundError, match="Org user with ID 999 not found"
        ):
            await use_case.execute(user_id)

        mock_repository.get_by_id.assert_called_once_with(user_id)

    async def test_get_user_role_default_user_role(self, use_case, mock_repository):
        """Test role retrieval when user has no role set (defaults to USER)."""
        # Arrange
        user_id = 123
        sample_user = MagicMock(spec=OrgUser)
        sample_user.id = 123
        sample_user.name = "Jane Doe"
        sample_user.email.value = "jane.doe@example.com"
        sample_user.role = None  # No role set

        mock_repository.get_by_id.return_value = sample_user

        # Act
        result = await use_case.execute(user_id)

        # Assert
        assert isinstance(result, UserRoleResponseDTO)
        assert result.current_role == OrgUserRoleEnum.USER  # Default role


class TestSetUserRoleUseCase:
    """Test cases for SetUserRoleUseCase."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        return AsyncMock()

    @pytest.fixture
    def mock_unit_of_work(self):
        """Create a mock unit of work."""
        uow = MagicMock(spec=UnitOfWork)
        uow.session = AsyncMock()
        uow.collect = MagicMock()
        uow.commit = AsyncMock()
        uow.__aenter__.return_value = uow
        uow.__aexit__.return_value = None
        return uow

    @pytest.fixture
    def use_case(self, mock_repository, mock_unit_of_work):
        """Create use case with mocks."""
        return SetUserRoleUseCase(
            repository=mock_repository,
            unit_of_work=mock_unit_of_work,
            logger=MagicMock(),
            audit_logger=AsyncMock(),
        )

    @pytest.fixture
    def sample_user(self):
        """Create a sample user for testing."""
        user = MagicMock(spec=OrgUser)
        user.id = 123
        user.name = "John Doe"
        user.email = Email("john.doe@example.com")
        user.role = OrgUserRoleEnum.USER
        user.updated_at = datetime.now(timezone.utc)
        return user

    @pytest.fixture
    def role_update_dto(self):
        """Create a role update DTO."""
        return UserRoleUpdateDTO(
            role=OrgUserRoleEnum.ADMIN, reason="Promoted to manage organization"
        )

    async def test_set_user_role_success(
        self, use_case, mock_repository, mock_unit_of_work, sample_user, role_update_dto
    ):
        """Test successful role update."""
        # Arrange
        user_id = 123
        actor_id = 456

        mock_repository.get_by_id.return_value = sample_user
        mock_repository.save.return_value = sample_user

        # Mock the event creation
        sample_user.change_role = MagicMock(return_value=(sample_user, MagicMock()))

        # Act
        result = await use_case.execute(user_id, role_update_dto, actor_id)

        # Assert
        assert isinstance(result, UserRoleResponseDTO)
        assert result.user_id == 123
        assert result.user_name == "John Doe"
        assert result.user_email == "john.doe@example.com"
        assert result.current_role == OrgUserRoleEnum.ADMIN
        assert result.previous_role == OrgUserRoleEnum.USER
        assert (
            result.changed_by == "456"
        )  # Changed from "Admin ID: 456" to "456" based on use case logic str(actor_id)
        assert result.reason == "Promoted to manage organization"

        # Verify repository calls
        mock_repository.get_by_id.assert_called_once_with(user_id)
        mock_repository.save.assert_called_once_with(sample_user)

        # Verify event collection
        mock_unit_of_work.collect.assert_called_once()

    async def test_set_user_role_user_not_found(
        self, use_case, mock_repository, mock_unit_of_work, role_update_dto
    ):
        """Test role update when user is not found."""
        # Arrange
        user_id = 999
        actor_id = 456

        mock_repository.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(
            OrgUserNotFoundError, match="Org user with ID 999 not found"
        ):
            await use_case.execute(user_id, role_update_dto, actor_id)

        # Verify repository calls
        mock_repository.get_by_id.assert_called_once_with(user_id)
        mock_repository.save.assert_not_called()
        mock_unit_of_work.collect.assert_not_called()

    async def test_set_user_role_without_actor(
        self, use_case, mock_repository, mock_unit_of_work, sample_user, role_update_dto
    ):
        """Test role update without actor ID."""
        # Arrange
        user_id = 123
        actor_id = None

        mock_repository.get_by_id.return_value = sample_user
        mock_repository.save.return_value = sample_user

        # Mock the event creation
        sample_user.change_role = MagicMock(return_value=(sample_user, MagicMock()))

        # Act
        result = await use_case.execute(user_id, role_update_dto, actor_id)

        # Assert
        assert isinstance(result, UserRoleResponseDTO)
        assert result.changed_by is None

        # Verify repository calls
        mock_repository.get_by_id.assert_called_once_with(user_id)
        mock_repository.save.assert_called_once()

    async def test_set_user_role_without_reason(
        self, use_case, mock_repository, mock_unit_of_work, sample_user
    ):
        """Test role update without reason."""
        # Arrange
        user_id = 123
        actor_id = 456
        role_update_dto = UserRoleUpdateDTO(role=OrgUserRoleEnum.ADMIN)  # No reason

        mock_repository.get_by_id.return_value = sample_user
        mock_repository.save.return_value = sample_user

        # Mock the event creation
        sample_user.change_role = MagicMock(return_value=(sample_user, MagicMock()))

        # Act
        result = await use_case.execute(user_id, role_update_dto, actor_id)

        # Assert
        assert isinstance(result, UserRoleResponseDTO)
        assert result.reason is None  # No reason provided
