"""Unit tests for ListOrgUsers use case."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.org_users.dto.request.list import (
    ListOrgUserDTO,
    SortField,
    SortOrder,
)
from app.application.org_users.dto.response.org_user_list_response import (
    OrgUserListResponseDTO,
)
from app.application.org_users.use_cases.list_org_users import ListOrgUsers
from app.domain.enums import OrgUserRoleEnum, OrgUserPermissionEnum, OrgUserStatusEnum
from app.domain.org_users.entities import OrgUser
from app.domain.org_users.repository import OrgUserRepository
from app.infrastructure.db.unit_of_work import UnitOfWork


@pytest.fixture
def mock_repository():
    """Create a mock OrgUserRepository."""
    return AsyncMock(spec=OrgUserRepository)


@pytest.fixture
def mock_unit_of_work():
    """Create a mock UnitOfWork."""
    uow = AsyncMock(spec=UnitOfWork)
    uow.session = AsyncMock()
    return uow


@pytest.fixture
def mock_logger():
    """Create a mock logger."""
    return MagicMock()


@pytest.fixture
def list_org_users_use_case(mock_repository, mock_unit_of_work, mock_logger):
    """Create ListOrgUsers use case with mocked dependencies."""
    return ListOrgUsers(
        repository=mock_repository,
        unit_of_work=mock_unit_of_work,
        logger=mock_logger,
    )


from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.username import Username
from app.domain.shared.value_objects.hashed_password import HashedPassword


@pytest.fixture
def sample_org_users():
    """Create sample org user entities for testing."""
    return [
        OrgUser(
            id=1,
            name="John Doe",
            email=Email("john.doe@example.com"),
            username=Username("johndoe"),
            password=HashedPassword("hashed_secret_123_long_enough_hash_value"),
            role=OrgUserRoleEnum.USER,
            permissions=[OrgUserPermissionEnum.LLM_USE],
            is_active=True,
            organization_id=1,
            created_at=datetime(2025, 1, 1),
            updated_at=datetime(2025, 1, 2),
        ),
        OrgUser(
            id=2,
            name="Jane Smith",
            email=Email("jane.smith@example.com"),
            username=Username("janesmith"),
            password=HashedPassword("hashed_secret_456_long_enough_hash_value"),
            role=OrgUserRoleEnum.ADMIN,
            permissions=[
                OrgUserPermissionEnum.LLM_USE,
                OrgUserPermissionEnum.USERS_MANAGE,
            ],
            is_active=True,
            organization_id=1,
            created_at=datetime(2025, 1, 3),
            updated_at=datetime(2025, 1, 4),
        ),
        OrgUser(
            id=3,
            name="Bob Johnson",
            email=Email("bob.johnson@example.com"),
            username=Username("bobjohnson"),
            password=HashedPassword("hashed_secret_789_long_enough_hash_value"),
            role=OrgUserRoleEnum.USER,
            permissions=[OrgUserPermissionEnum.LLM_USE],
            is_active=False,
            organization_id=2,
            created_at=datetime(2025, 1, 5),
            updated_at=datetime(2025, 1, 6),
        ),
    ]


class TestListOrgUsers:
    """Test cases for ListOrgUsers use case."""

    @pytest.mark.asyncio
    async def test_list_org_users_basic(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test basic org user listing without filters."""
        # Arrange
        dto = ListOrgUserDTO(page=1, page_size=20)

        mock_repository.get_org_users_paginated.return_value = (sample_org_users, 3)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert isinstance(result, OrgUserListResponseDTO)
        assert len(result.items) == 3
        assert result.meta.total == 3
        assert result.meta.page == 1
        assert result.meta.page_size == 20
        assert result.meta.total_pages == 1
        assert result.meta.has_next is False
        assert result.meta.has_previous is False

        # Verify repository call
        mock_repository.get_org_users_paginated.assert_called_once_with(
            organization_id=None,
            page=1,
            page_size=20,
            search=None,
            filters=mock_repository.get_org_users_paginated.call_args[1]["filters"],
            sort_by="created_at",
            sort_order="desc",
        )

    @pytest.mark.asyncio
    async def test_list_org_users_with_search(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing with search term."""
        # Arrange
        dto = ListOrgUserDTO(page=1, page_size=10, search="john")

        mock_repository.get_org_users_paginated.return_value = (sample_org_users[:2], 2)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 2
        assert result.meta.total == 2
        assert result.meta.page == 1
        assert result.meta.page_size == 10

        # Verify search term is passed to filters
        call_args = mock_repository.get_org_users_paginated.call_args
        filters = call_args[1]["filters"]
        assert filters.search == "john"

    @pytest.mark.asyncio
    async def test_list_org_users_with_role_filter(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing with role filter."""
        # Arrange
        dto = ListOrgUserDTO(page=1, page_size=10, role=OrgUserRoleEnum.USER)

        mock_repository.get_org_users_paginated.return_value = (sample_org_users[:2], 2)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 2
        assert result.meta.total == 2

        # Verify role filter is applied
        call_args = mock_repository.get_org_users_paginated.call_args
        filters = call_args[1]["filters"]
        assert filters.role == "user"

    @pytest.mark.asyncio
    async def test_list_org_users_with_status_filter(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing with status filter."""
        # Arrange
        dto = ListOrgUserDTO(page=1, page_size=10, status=OrgUserStatusEnum.ACTIVE)

        mock_repository.get_org_users_paginated.return_value = (sample_org_users[:2], 2)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 2
        assert result.meta.total == 2

        # Verify status filter is applied
        call_args = mock_repository.get_org_users_paginated.call_args
        filters = call_args[1]["filters"]
        assert filters.status == "active"

    @pytest.mark.asyncio
    async def test_list_org_users_with_permissions_filter(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing with permissions filter."""
        # Arrange
        dto = ListOrgUserDTO(
            page=1, page_size=10, permissions=[OrgUserPermissionEnum.LLM_USE]
        )

        mock_repository.get_org_users_paginated.return_value = (sample_org_users[:2], 2)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 2
        assert result.meta.total == 2

        # Verify permissions filter is applied
        call_args = mock_repository.get_org_users_paginated.call_args
        filters = call_args[1]["filters"]
        assert filters.permissions == [OrgUserPermissionEnum.LLM_USE]

    @pytest.mark.asyncio
    async def test_list_org_users_with_organization_filter(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing with organization filter."""
        # Arrange
        dto = ListOrgUserDTO(page=1, page_size=10, organization_id=1)

        mock_repository.get_org_users_paginated.return_value = (sample_org_users[:2], 2)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 2
        assert result.meta.total == 2

        # Verify organization filter is applied
        call_args = mock_repository.get_org_users_paginated.call_args
        assert call_args[1]["organization_id"] == 1
        filters = call_args[1]["filters"]
        assert filters.organization_id == 1

    @pytest.mark.asyncio
    async def test_list_org_users_with_active_filter(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing with active status filter."""
        # Arrange
        dto = ListOrgUserDTO(page=1, page_size=10, is_active=True)

        mock_repository.get_org_users_paginated.return_value = (sample_org_users[:2], 2)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 2
        assert result.meta.total == 2

        # Verify active filter is applied
        call_args = mock_repository.get_org_users_paginated.call_args
        filters = call_args[1]["filters"]
        assert filters.is_active is True

    @pytest.mark.asyncio
    async def test_list_org_users_with_date_filter(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing with created_after date filter."""
        # Arrange
        created_after = datetime(2025, 1, 3)
        dto = ListOrgUserDTO(page=1, page_size=10, created_after=created_after)

        mock_repository.get_org_users_paginated.return_value = (sample_org_users[1:], 2)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 2
        assert result.meta.total == 2

        # Verify date filter is applied
        call_args = mock_repository.get_org_users_paginated.call_args
        filters = call_args[1]["filters"]
        assert filters.created_after == created_after

    @pytest.mark.asyncio
    async def test_list_org_users_with_sorting(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing with sorting."""
        # Arrange
        dto = ListOrgUserDTO(
            page=1, page_size=10, sort_by=SortField.NAME, sort_order=SortOrder.ASC
        )

        mock_repository.get_org_users_paginated.return_value = (sample_org_users, 3)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 3
        assert result.meta.total == 3

        # Verify sorting is applied
        call_args = mock_repository.get_org_users_paginated.call_args
        assert call_args[1]["sort_by"] == "name"
        assert call_args[1]["sort_order"] == "asc"

    @pytest.mark.asyncio
    async def test_list_org_users_with_include_inactive(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing with include_inactive flag."""
        # Arrange
        dto = ListOrgUserDTO(page=1, page_size=10, include_inactive=True)

        mock_repository.get_org_users_paginated.return_value = (sample_org_users, 3)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 3
        assert result.meta.total == 3

        # Verify include_inactive is applied
        call_args = mock_repository.get_org_users_paginated.call_args
        filters = call_args[1]["filters"]
        assert filters.include_inactive is True
        assert filters.is_active is None  # Should be None when include_inactive is True

    @pytest.mark.asyncio
    async def test_list_org_users_pagination(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing pagination."""
        # Arrange
        dto = ListOrgUserDTO(page=2, page_size=2)

        mock_repository.get_org_users_paginated.return_value = (
            sample_org_users[2:3],
            5,
        )

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 1  # Only 1 user on page 2
        assert result.meta.total == 5
        assert result.meta.page == 2
        assert result.meta.page_size == 2
        assert result.meta.total_pages == 3  # (5 + 2 - 1) // 2 = 3
        assert result.meta.has_next is True  # Page 2 < 3
        assert result.meta.has_previous is True  # Page 2 > 1

    @pytest.mark.asyncio
    async def test_list_org_users_empty_result(
        self, list_org_users_use_case, mock_repository, mock_unit_of_work
    ):
        """Test org user listing with no results."""
        # Arrange
        dto = ListOrgUserDTO(page=1, page_size=10, search="nonexistent")

        mock_repository.get_org_users_paginated.return_value = ([], 0)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 0
        assert result.meta.total == 0
        assert result.meta.page == 1
        assert result.meta.page_size == 10
        assert result.meta.total_pages == 0
        assert result.meta.has_next is False
        assert result.meta.has_previous is False

    @pytest.mark.asyncio
    async def test_list_org_users_complex_filters(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test org user listing with multiple filters combined."""
        # Arrange
        created_after = datetime(2025, 1, 2)
        dto = ListOrgUserDTO(
            page=1,
            page_size=5,
            search="john",
            organization_id=1,
            role=OrgUserRoleEnum.USER,
            status=OrgUserStatusEnum.ACTIVE,
            permissions=[OrgUserPermissionEnum.LLM_USE],
            is_active=True,
            created_after=created_after,
            sort_by=SortField.CREATED_AT,
            sort_order=SortOrder.DESC,
            include_inactive=False,
        )

        mock_repository.get_org_users_paginated.return_value = (sample_org_users[:1], 1)

        # Act
        result = await list_org_users_use_case.execute(dto)

        # Assert
        assert len(result.items) == 1
        assert result.meta.total == 1

        # Verify all filters are applied
        call_args = mock_repository.get_org_users_paginated.call_args
        assert call_args[1]["organization_id"] == 1
        assert call_args[1]["sort_by"] == "created_at"
        assert call_args[1]["sort_order"] == "desc"

        filters = call_args[1]["filters"]
        assert filters.search == "john"
        assert filters.organization_id == 1
        assert filters.role == "user"
        assert filters.status == "active"
        assert filters.permissions == [OrgUserPermissionEnum.LLM_USE]
        assert filters.is_active is True
        assert filters.created_after == created_after
        assert filters.include_inactive is False

    @pytest.mark.asyncio
    async def test_list_org_users_logger_called(
        self,
        list_org_users_use_case,
        mock_repository,
        mock_unit_of_work,
        sample_org_users,
    ):
        """Test that logger is called with correct parameters."""
        # Arrange
        dto = ListOrgUserDTO(page=1, page_size=10, search="test")
        mock_repository.get_org_users_paginated.return_value = (sample_org_users, 2)

        # Act
        await list_org_users_use_case.execute(dto)

        # Assert
        assert list_org_users_use_case._logger.info.call_count == 2
        calls = list_org_users_use_case._logger.info.call_args_list
        assert "Listing org users" in calls[0][0][0]
