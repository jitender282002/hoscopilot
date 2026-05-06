from __future__ import annotations

from abc import abstractmethod, ABC
from typing import Optional, Union, List, Tuple, TYPE_CHECKING

from pydantic import EmailStr

from app.domain.enums import AdminRoleEnum

if TYPE_CHECKING:
    from app.application.admin_users.dto.request.filters import AdminUserFilters
    from app.domain.admin_users.entities import AdminUser
    from app.domain.shared.value_objects.hashed_password import HashedPassword


class AdminUserReader(ABC):
    """Interface for reading admin user data."""

    @abstractmethod
    async def get_by_id(self, user_id: int) -> Optional["AdminUser"]:
        ...

    @abstractmethod
    async def get_by_id_including_deleted(self, user_id: int) -> Optional["AdminUser"]:
        """Get admin by ID including soft-deleted records (for restore operations)."""
        ...

    @abstractmethod
    async def get_by_email(self, email: EmailStr) -> Optional["AdminUser"]:
        ...

    @abstractmethod
    async def get_by_email_or_username(self, identifier: str) -> Optional["AdminUser"]:
        """Get admin by email or username in a single query."""
        ...

    @abstractmethod
    async def get_by_name(self, name: str) -> Optional["AdminUser"]:
        ...

    @abstractmethod
    async def get_by_username(self, username: str) -> Optional["AdminUser"]:
        ...

    @abstractmethod
    async def list_all(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional["AdminUserFilters"] = None,
    ) -> List["AdminUser"]:
        ...


class AdminUserWriter(ABC):
    """Interface for writing admin user data."""

    @abstractmethod
    async def create(self, entity: "AdminUser") -> "AdminUser":
        ...

    @abstractmethod
    async def update(self, entity: "AdminUser") -> "AdminUser":
        ...

    @abstractmethod
    async def save(self, entity: "AdminUser") -> "AdminUser":
        ...

    @abstractmethod
    async def soft_delete(self, user_id: int) -> bool:
        ...

    @abstractmethod
    async def restore(self, user_id: int) -> Optional["AdminUser"]:
        ...


class AdminUserStatusManager(ABC):
    """Interface for managing admin user status."""

    @abstractmethod
    async def activate(self, user_id: int) -> Optional["AdminUser"]:
        ...

    @abstractmethod
    async def deactivate(self, user_id: int) -> Optional["AdminUser"]:
        ...

    @abstractmethod
    async def change_role(self, user_id: int, role: AdminRoleEnum) -> bool:
        ...

    @abstractmethod
    async def change_password(
        self, user_id: int, new_password: "HashedPassword"
    ) -> bool:
        ...


class AdminUserValidator(ABC):
    """Interface for validating admin user existence."""

    @abstractmethod
    async def exists_by_id(self, user_id: int) -> bool:
        ...

    @abstractmethod
    async def exists_by_email(self, email: EmailStr) -> bool:
        ...

    @abstractmethod
    async def exists_by_name(self, name: str) -> bool:
        ...

    @abstractmethod
    async def exists_by_username(self, username: str) -> bool:
        ...


class AdminUserRepository(
    AdminUserReader, AdminUserWriter, AdminUserStatusManager, AdminUserValidator
):
    """Combined admin user repository interface."""

    @abstractmethod
    async def create_bulk(
        self, entities: List["AdminUser"]
    ) -> List[Optional["AdminUser"]]:
        ...

    @abstractmethod
    async def delete(self, user_id: int) -> bool:
        ...

    @abstractmethod
    async def get_by_any(
        self, identifier: Union[int, EmailStr, str]
    ) -> Optional["AdminUser"]:
        ...

    @abstractmethod
    async def bulk_exists_by_emails_usernames(
        self, emails: List[str], usernames: List[str]
    ) -> tuple[set[str], set[str]]:
        ...

    @abstractmethod
    async def exists_any(self, identifier: Union[int, EmailStr, str]) -> bool:
        ...

    @abstractmethod
    async def list_with_filters(
        self, filters: "AdminUserFilters", skip: int = 0, limit: int = 100
    ) -> Tuple[List["AdminUser"], int]:
        ...

    @abstractmethod
    async def verify_credentials(
        self, identifier: str, password: str
    ) -> Optional["AdminUser"]:
        """Verify credentials (handles both email and username)."""
        ...

    @abstractmethod
    async def count_admins_by_role(self, role: AdminRoleEnum) -> int:
        ...

    @abstractmethod
    async def get_admin_users_paginated(
        self,
        page: Optional[int],
        page_size: Optional[int],
        search: Optional[str],
        filters: "AdminUserFilters",
        sort_by: Optional[str],
        sort_order: Optional[str],
    ) -> Tuple[List["AdminUser"], int]:
        ...
