"""Permissions Catalog Repository Implementation."""
from __future__ import annotations

from typing import List

from app.domain.permissions_catalog.entities import Permission
from app.domain.permissions_catalog.interfaces import PermissionsCatalogRepositoryInterface
from sqlalchemy import select
from app.infrastructure.db.models.permission import PermissionModel
from app.infrastructure.db.repositories.base import BaseRepository


class PermissionsCatalogRepositoryImpl(BaseRepository[PermissionModel], PermissionsCatalogRepositoryInterface):
    """Permissions Catalog repository implementation using SQLAlchemy."""

    model = PermissionModel

    async def find_by_resource(self, resource: str) -> List[Permission]:
        """Find permissions by resource."""
        stmt = select(self.model).where(self.model.resource == resource)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [self._to_domain(row) for row in rows]

    async def find_by_action(self, action: str) -> List[Permission]:
        """Find permissions by action."""
        stmt = select(self.model).where(self.model.action == action)
        result = await self.session.execute(stmt)
        rows = result.scalars().all()
        return [self._to_domain(row) for row in rows]

    def _to_domain(self, model: PermissionModel) -> Permission:
        """Convert model to domain entity."""
        return Permission(
            resource=model.resource,
            action=model.action,
            description=model.description,
        )
