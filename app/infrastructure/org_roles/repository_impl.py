from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy import select

from app.domain.org_roles.interfaces import OrgRoleRepository
from app.domain.org_users.services.permission_validator import (
    PermissionValidator,
    PermissionValidationResult,
)
from app.infrastructure.db.models.org_role import OrgRoleModel
from app.infrastructure.db.models.permissions_catalog import PermissionsCatalog
from app.infrastructure.db.unit_of_work import get_current_session


class OrgRoleRepositoryImpl(OrgRoleRepository):
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        permission_validator: Optional[PermissionValidator] = None,
    ):
        self._session_factory = session_factory
        self._permission_validator = permission_validator

    @asynccontextmanager
    async def _get_session(self) -> AsyncIterator[AsyncSession]:
        """Get session from context or create a new one."""
        session = get_current_session()
        if session:
            yield session
        else:
            async with self._session_factory() as session:
                yield session

    async def get_by_id(self, role_id: int) -> Optional[OrgRoleModel]:
        async with self._get_session() as session:
            return await session.get(OrgRoleModel, role_id)

    async def exists_by_name(self, organization_id: int, name: str) -> bool:
        async with self._get_session() as session:
            stmt = select(OrgRoleModel).where(
                and_(
                    OrgRoleModel.organization_id == organization_id,
                    OrgRoleModel.name == name,
                    OrgRoleModel.deleted_at.is_(None),
                )
            )
            model = await session.scalar(stmt)
            return model is not None

    async def validate_permissions(
        self, permissions: List[str]
    ) -> PermissionValidationResult:
        """Validate permissions using the PermissionValidator service."""
        async with self._get_session() as session:
            if self._permission_validator:
                # Use the advanced permission validator
                return await self._permission_validator.validate_permissions(
                    permissions, session
                )
            else:
                # Fallback to basic validation for backward compatibility
                if not permissions:
                    return PermissionValidationResult(
                        is_valid=True,
                        valid_permissions=[],
                        invalid_permissions=[],
                        warnings=[],
                    )

                stmt = select(PermissionsCatalog.permission_key)
                rows = (await session.execute(stmt)).scalars().all()
                allowed = set(rows)
                invalid = [p for p in permissions if p not in allowed]
                valid = [p for p in permissions if p in allowed]

                return PermissionValidationResult(
                    is_valid=len(invalid) == 0,
                    valid_permissions=valid,
                    invalid_permissions=invalid,
                    warnings=[],
                )

    async def create(
        self,
        organization_id: int,
        name: str,
        permissions: List[str],
    ) -> OrgRoleModel:
        async with self._get_session() as session:
            model = OrgRoleModel(
                organization_id=organization_id,
                name=name,
                permissions={"permissions": permissions},
            )
            session.add(model)
            await session.flush()
            await session.refresh(model)
            return model

    async def update(
        self,
        role: OrgRoleModel,
        name: Optional[str],
        permissions: Optional[List[str]],
    ) -> OrgRoleModel:
        async with self._get_session() as session:
            if name is not None:
                role.name = name
            if permissions is not None:
                role.permissions = {"permissions": permissions}
            await session.flush()
            await session.refresh(role)
            return role

    async def delete(self, role: OrgRoleModel) -> bool:
        async with self._get_session() as session:
            role.deleted_at = role.deleted_at or role.updated_at
            await session.flush()
            return True

    async def list_by_org(self, organization_id: int) -> List[OrgRoleModel]:
        async with self._get_session() as session:
            stmt = (
                select(OrgRoleModel)
                .where(
                    and_(
                        OrgRoleModel.organization_id == organization_id,
                        OrgRoleModel.deleted_at.is_(None),
                    )
                )
                .order_by(OrgRoleModel.created_at.desc())
            )
            result = await session.execute(stmt)
            return result.unique().scalars().all()
