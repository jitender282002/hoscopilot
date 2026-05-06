from __future__ import annotations

from abc import abstractmethod, ABC
from typing import Optional, Union, List, Tuple

from pydantic import EmailStr

from app.application.org_users.dto.request.filters import OrgUserFilters
from app.domain.enums.organization import (
    OrgUserRoleEnum,
    OrgUserPermissionEnum,
    OrgUserStatusEnum,
)
from app.domain.org_users.entities import OrgUser


class OrgUserReader(ABC):
    """Interface for reading organization user data."""

    @abstractmethod
    async def get_by_id(
        self, user_id: int, include_deleted: bool = False
    ) -> Optional[OrgUser]:
        """Get org user by ID.

        Args:
            user_id: User ID
            include_deleted: Whether to include soft-deleted users

        Returns:
            Optional[OrgUser]: User if found, None otherwise
        """
        ...

    @abstractmethod
    async def find_active_user_by_identifier(
        self, identifier: str
    ) -> Optional[OrgUser]:
        """Find first active user by identifier (email or username) across all organizations."""
        ...

    @abstractmethod
    async def get_by_email(
        self, email: EmailStr, organization_id: int
    ) -> Optional[OrgUser]:
        ...

    @abstractmethod
    async def get_users_by_email(self, email: EmailStr) -> List[OrgUser]:
        """Get all org users associated with an email address."""
        ...

    @abstractmethod
    async def get_by_username(
        self, username: str, organization_id: int
    ) -> Optional[OrgUser]:
        ...

    @abstractmethod
    async def list(
        self, organization_id: int, page: int, page_size: int
    ) -> List[OrgUser]:
        ...

    @abstractmethod
    async def get_by_any(
        self,
        filters: Union[OrgUserFilters, List[OrgUserFilters]],
        limit_one: bool,
    ) -> Optional[OrgUser]:
        ...

    @abstractmethod
    async def get_org_users_paginated(
        self,
        organization_id: int,
        page: Optional[int],
        page_size: Optional[int],
        search: Optional[str],
        filters: OrgUserFilters,
        sort_by: Optional[str],
        sort_order: Optional[str],
    ) -> Tuple[List[OrgUser], int]:
        ...

    @abstractmethod
    async def get_by_organization_and_role(
        self, organization_id: int, role: OrgUserRoleEnum
    ) -> List[OrgUser]:
        ...

    @abstractmethod
    async def get_by_organization_and_status(
        self, organization_id: int, status: OrgUserStatusEnum
    ) -> List[OrgUser]:
        ...

    @abstractmethod
    async def get_by_organization_and_permission(
        self,
        organization_id: int,
        permission: OrgUserPermissionEnum,
    ) -> List[OrgUser]:
        ...


class OrgUserWriter(ABC):
    """Interface for writing organization user data."""

    @abstractmethod
    async def create(self, entity: OrgUser) -> OrgUser:
        ...

    @abstractmethod
    async def update(self, entity: OrgUser) -> OrgUser:
        ...

    @abstractmethod
    async def save(self, entity: OrgUser) -> OrgUser:
        ...

    @abstractmethod
    async def soft_delete(self, user_id: int) -> bool:
        ...

    @abstractmethod
    async def restore(self, user_id: int) -> Optional[OrgUser]:
        ...

    @abstractmethod
    async def delete(self, user_id: int) -> bool:
        ...

    @abstractmethod
    async def create_bulk(self, entities: List[OrgUser]) -> List[Optional[OrgUser]]:
        ...


class OrgUserStatusManager(ABC):
    """Interface for managing organization user status."""

    @abstractmethod
    async def activate(self, user_id: int) -> Optional[OrgUser]:
        ...

    @abstractmethod
    async def deactivate(self, user_id: int) -> Optional[OrgUser]:
        ...

    @abstractmethod
    async def change_role(self, user_id: int, role: str) -> bool:
        ...

    @abstractmethod
    async def change_permissions(self, user_id: int, permissions: List[str]) -> bool:
        ...

    @abstractmethod
    async def change_status(self, user_id: int, status: str) -> bool:
        ...

    @abstractmethod
    async def change_password(self, user_id: int, hashed_password: str) -> bool:
        ...


class OrgUserValidator(ABC):
    """Interface for validating organization user existence."""

    @abstractmethod
    async def exists_any(
        self,
        filters: Union[OrgUserFilters, List[OrgUserFilters]],
    ) -> bool:
        ...

    @abstractmethod
    async def exists_by_email(
        self,
        email: EmailStr,
        organization_id: int,
        exclude_user_id: Optional[int] = None,
    ) -> bool:
        ...

    @abstractmethod
    async def exists_by_username(
        self,
        username: str,
        organization_id: int,
        exclude_user_id: Optional[int] = None,
    ) -> bool:
        ...


class OrgUserAuthenticator(ABC):
    """Interface for organization user authentication."""

    @abstractmethod
    async def verify_credentials(
        self,
        email: EmailStr,
        password: str,
        organization_id: int,
    ) -> Optional[OrgUser]:
        ...


class OrgUserRepository(
    OrgUserReader,
    OrgUserWriter,
    OrgUserStatusManager,
    OrgUserValidator,
    OrgUserAuthenticator,
):
    """Combined organization user repository interface."""

    @abstractmethod
    async def count_users_by_role(
        self, role: OrgUserRoleEnum, organization_id: int
    ) -> int:
        ...

    @abstractmethod
    async def count_users_by_status(
        self, status: OrgUserStatusEnum, organization_id: int
    ) -> int:
        ...
