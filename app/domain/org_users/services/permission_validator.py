"""Permission validation service for custom roles."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List, Set, Optional, Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.permissions import ROLE_PERMISSIONS, Permission
from app.domain.enums import AdminRoleEnum, OrgUserRoleEnum

logger = logging.getLogger(__name__)


@dataclass
class PermissionValidationResult:
    """Result of permission validation."""

    is_valid: bool
    valid_permissions: List[str]
    invalid_permissions: List[str]
    warnings: List[str]
    cached: bool = False


class PermissionValidator:
    """Service for validating and managing role permissions."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        cache: Optional[Any] = None,
    ):
        self._session_factory = session_factory
        self._logger = logger

    async def validate_permissions(
        self, permissions: List[str], session: Optional[AsyncSession] = None
    ) -> PermissionValidationResult:
        """
        Validate a list of permission keys.
        """
        # Simplistic implementation as we don't have dynamic permissions anymore
        return PermissionValidationResult(
            is_valid=True,
            valid_permissions=permissions,
            invalid_permissions=[],
            warnings=[],
            cached=False,
        )

    async def get_user_permissions(
        self,
        user_id: int,
        user_role: str,
        organization_id: int,
        user_type: str = "org_user",
        session: Optional[AsyncSession] = None,
    ) -> Set[str]:
        """
        Get all permissions for a user based on their static Enum role.
        """
        # Check for superadmin
        if str(user_role).upper() == "SUPERADMIN":
            return {p.value for p in Permission}

        # Convert string role to enum for lookup
        lookup_role = user_role
        if isinstance(user_role, str):
            try:
                if hasattr(AdminRoleEnum, user_role.upper()):
                    lookup_role = getattr(AdminRoleEnum, user_role.upper())
                elif hasattr(OrgUserRoleEnum, user_role.upper()):
                    lookup_role = getattr(OrgUserRoleEnum, user_role.upper())
            except (AttributeError, TypeError):
                pass

        # Start with base role permissions
        base_permissions = ROLE_PERMISSIONS.get(lookup_role, set())

        return {perm.value for perm in base_permissions}

    # Deprecated/No-op methods to prevent immediate interface breakage if called
    def invalidate_cache(self, role_id: Optional[int] = None) -> None:
        pass
