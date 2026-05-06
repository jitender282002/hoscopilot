from __future__ import annotations

from abc import ABC
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncIterator
from typing import List, Optional, Union, Tuple

from pydantic import EmailStr
from sqlalchemy import and_, func, or_, select, update as sa_update, asc, desc
from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import joinedload

from app.application.org_users.dto.request.filters import OrgUserFilters
from app.core.security import Argon2PasswordService, JWTService
from app.domain.enums import OrgUserRoleEnum, OrgUserPermissionEnum, OrgUserStatusEnum
from app.domain.org_users.entities import OrgUser
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.infrastructure.db.models.org_users.user import OrgUserModel
from app.infrastructure.db.unit_of_work import get_current_session, UnitOfWork
from app.infrastructure.org_users.mapper import OrgUserMapper


class OrgUserRepositoryImpl(OrgUserRepository, ABC):
    """Implementation of OrgUserRepository using async session factory for session management."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        password_service: Argon2PasswordService,
        jwt_service: JWTService,
    ) -> None:
        """Initialize repository with unit of work and password service.

        Args:
            unit_of_work: Unit of Work for transaction and event management
            password_service: DI-provided password service
            jwt_service: JWT service for token operations
        """
        self.unit_of_work = unit_of_work
        self._password_service = password_service
        self._jwt_service = jwt_service

    @asynccontextmanager
    async def _get_session(self) -> AsyncIterator[AsyncSession]:
        """Get session from unit of work context.

        Note: This method MUST be called within an active UoW context.
        It will raise an error if no session is available to prevent
        accidental creation of nested transactions.
        """
        session = get_current_session()
        if session:
            yield session
        else:
            raise RuntimeError(
                "Repository method called outside of Unit of Work context. "
                "All repository operations must be performed within a UoW context manager."
            )

    # -------------------------------------------
    # Helper
    # -------------------------------------------
    @staticmethod
    def _build_filter(filters: OrgUserFilters):
        """Build SQLAlchemy conditions from filters DTO.

        Args:
            filters: Filter criteria

        Returns:
            list: List of SQLAlchemy conditions
        """
        data = filters.model_dump(exclude_none=True)

        # Only build conditions for fields that actually exist on the model.
        # This avoids AttributeError for flags like "include_inactive" that
        # are used at the application layer but are not DB columns.
        conditions = []
        for field, value in data.items():
            if not hasattr(OrgUserModel, field):
                # Skip non-column fields (e.g. include_inactive)
                continue
            conditions.append(getattr(OrgUserModel, field) == value)

        # Always exclude soft-deleted records unless explicitly requested
        conditions.append(OrgUserModel.deleted_at.is_(None))

        return conditions

    # -------------------- CRUD --------------------
    async def create(self, entity: OrgUser) -> OrgUser:
        """Create a new org user.

        Args:
            entity: OrgUser entity to create

        Returns:
            OrgUser: Created entity
        """
        async with self._get_session() as session:
            model = OrgUserMapper.to_model(entity)
            session.add(model)
            await session.flush()
            await session.refresh(model)
            return OrgUserMapper.to_domain(model)

    async def update(self, entity: OrgUser) -> OrgUser:
        """Update an existing org user.

        Args:
            entity: OrgUser entity with updates

        Returns:
            OrgUser: Updated entity
        """
        async with self._get_session() as session:
            stmt = (
                sa_update(OrgUserModel)
                .where(OrgUserModel.id == entity.id)
                .values(
                    name=entity.name,
                    email=entity.email.value,
                    username=entity.username.value,
                    password=entity.password.value,  # Extract string value from HashedPassword
                    is_active=entity.is_active,
                    role=entity.role,
                    permissions=entity.permissions,
                    status=entity.status,
                    organization_id=entity.organization_id,
                    created_by=entity.created_by,
                    last_login_at=entity.last_login_at,
                    profile_photo_url=entity.profile_photo_url,
                    updated_at=entity.updated_at,
                    deleted_at=entity.deleted_at,
                    deleted_by_admin_id=entity.deleted_by_admin_id,
                    deleted_by_org_user_id=entity.deleted_by_org_user_id,
                    restored_at=entity.restored_at,
                    restored_by_admin_id=entity.restored_by_admin_id,
                    restored_by_org_user_id=entity.restored_by_org_user_id,
                )
            )
            await session.execute(stmt)
            await session.flush()

            # Return updated entity
            return await self.get_by_id(entity.id)

    async def delete(self, user_id: int):
        """Soft delete an org user by ID."""
        return await self.soft_delete(user_id)

    async def soft_delete(self, user_id: int) -> bool:
        """Perform soft delete on an org user.

        Args:
            user_id: ID of user to delete

        Returns:
            bool: True if successful
        """
        async with self._get_session() as session:
            stmt = (
                sa_update(OrgUserModel)
                .where(OrgUserModel.id == int(user_id))
                .values(
                    deleted_at=utcnow(),
                    is_active=False,
                    status=OrgUserStatusEnum.INACTIVE,
                )
            )
            await session.execute(stmt)
            await session.flush()
            return True

    async def restore(self, user_id: int) -> Optional[OrgUser]:
        """Restore a soft-deleted organization user."""
        async with self._get_session() as session:
            # Need to fetch even deleted users
            stmt = select(OrgUserModel).where(OrgUserModel.id == user_id)
            result = await session.execute(stmt)
            model = result.unique().scalar_one_or_none()

            if not model:
                return None

            user = OrgUserMapper.to_domain(model)
            if not user.deleted_at:
                return user  # Already active

            restored_user = user.restore()
            return await self.update(restored_user)

    async def save(self, entity: OrgUser) -> OrgUser:
        """Save (create or update) an org user."""
        if entity.id is None:
            return await self.create(entity)
        else:
            return await self.update(entity)

    async def get_by_any(
        self,
        filters: Union[OrgUserFilters, List[OrgUserFilters]],
        limit_one: bool,
    ) -> Optional[OrgUser]:
        """Find user matching ANY of the provided filter sets.

        Args:
            filters: One or more filter objects (OR logic between them)
            limit_one: If True, return only first match

        Returns:
            Optional[OrgUser]: Found user or None
        """
        async with self._get_session() as session:
            if isinstance(filters, OrgUserFilters):
                filters = [filters]

            conditions = []
            for f in filters:
                filter_conditions = self._build_filter(f)
                if filter_conditions:
                    conditions.append(and_(*filter_conditions))

            if not conditions:
                return None

            query = select(OrgUserModel).where(or_(*conditions))
            if limit_one:
                query = query.limit(1)
                model = await session.scalar(query)
                return OrgUserMapper.to_domain(model) if model else None
            else:
                # For limit_one=False, return first result or None
                query = query.limit(1)
                model = await session.scalar(query)
                return OrgUserMapper.to_domain(model) if model else None

    async def get_by_id(
        self, user_id: int, include_deleted: bool = False
    ) -> Optional[OrgUser]:
        async with self._get_session() as session:
            conditions = [OrgUserModel.id == int(user_id)]
            if not include_deleted:
                conditions.append(OrgUserModel.deleted_at.is_(None))

            stmt = select(OrgUserModel).where(and_(*conditions))
            result = await session.execute(stmt)
            model = result.unique().scalar_one_or_none()
            return OrgUserMapper.to_domain(model) if model else None

    async def get_by_email(
        self, email: EmailStr, organization_id: int
    ) -> Optional[OrgUser]:
        async with self._get_session() as session:
            # Convert Email value object to string if needed
            email_str = str(email) if hasattr(email, 'value') else email
            stmt = select(OrgUserModel).where(
                and_(
                    OrgUserModel.email == email_str,
                    OrgUserModel.organization_id == organization_id,
                    OrgUserModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            model = result.unique().scalar_one_or_none()
            return OrgUserMapper.to_domain(model) if model else None

    async def get_users_by_email(self, email: EmailStr) -> List[OrgUser]:
        async with self._get_session() as session:
            stmt = select(OrgUserModel).where(
                and_(
                    OrgUserModel.email == email,
                    OrgUserModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            models = result.unique().scalars().all()
            return [OrgUserMapper.to_domain(model) for model in models]

    async def find_active_user_by_identifier(
        self, identifier: str
    ) -> Optional[OrgUser]:
        async with self._get_session() as session:
            # Check if identifier looks like an email
            if "@" in identifier and "." in identifier.split("@")[-1]:
                # Try email first
                stmt = (
                    select(OrgUserModel)
                    .where(
                        and_(
                            OrgUserModel.email == identifier,
                            OrgUserModel.is_active,
                            OrgUserModel.deleted_at.is_(None),
                        )
                    )
                    .limit(1)
                )
            else:
                # Try username
                stmt = (
                    select(OrgUserModel)
                    .where(
                        and_(
                            OrgUserModel.username == identifier,
                            OrgUserModel.is_active,
                            OrgUserModel.deleted_at.is_(None),
                        )
                    )
                    .limit(1)
                )

            result = await session.execute(stmt)
            model = result.unique().scalar_one_or_none()

            # If not found yet and simpler identifier check failed, maybe try the other field just in case
            # But usually exact match on expected field is safer.
            # Let's stick to: if email-like -> check email; else -> check username.

            return OrgUserMapper.to_domain(model) if model else None

    async def get_by_username(
        self, username: str, organization_id: int
    ) -> Optional[OrgUser]:
        async with self._get_session() as session:
            stmt = select(OrgUserModel).where(
                and_(
                    OrgUserModel.username == username,
                    OrgUserModel.organization_id == organization_id,
                    OrgUserModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            model = result.unique().scalar_one_or_none()
            return OrgUserMapper.to_domain(model) if model else None

    async def list(
        self,
        organization_id: int,
        page: int,
        page_size: int,
    ) -> list[OrgUser]:
        async with self._get_session() as session:
            offset = (page - 1) * page_size
            stmt = (
                select(OrgUserModel)
                .options(
                    joinedload(OrgUserModel.organization),
                    joinedload(OrgUserModel.created_by_admin),
                )
                .where(
                    and_(
                        OrgUserModel.organization_id == organization_id,
                        OrgUserModel.deleted_at.is_(None),
                    )
                )
                .offset(offset)
                .limit(page_size)
                .order_by(desc(OrgUserModel.created_at))
            )
            result = await session.execute(stmt)
            models = result.unique().scalars().all()
            return [OrgUserMapper.to_domain(model) for model in models]

    # ------------------- Auth & Security -----------
    async def verify_credentials(
        self,
        email: EmailStr,
        password: str,
        organization_id: int,
    ) -> Optional[OrgUser]:
        async with self._get_session() as session:
            user = await self.get_by_email(email, organization_id)
            if not user or not user.is_active:
                return None

            if self._password_service.verify_password(password, user.password.value):
                return user
            return None

    async def change_password(self, user_id: int, hashed_password: str) -> bool:
        async with self._get_session() as session:
            stmt = (
                sa_update(OrgUserModel)
                .where(OrgUserModel.id == int(user_id))
                .values(password=hashed_password, updated_at=utcnow())
            )
            await session.execute(stmt)
            await session.flush()
            return True

    async def change_role(self, user_id: int, role: str) -> bool:
        async with self._get_session() as session:
            role_enum = OrgUserRoleEnum(role)
            stmt = (
                sa_update(OrgUserModel)
                .where(OrgUserModel.id == int(user_id))
                .values(role=role_enum, updated_at=utcnow())
            )
            await session.execute(stmt)
            await session.flush()
            return True

    async def change_permissions(self, user_id: int, permissions: List[str]) -> bool:
        async with self._get_session() as session:
            permission_enums = [OrgUserPermissionEnum(p) for p in permissions]
            stmt = (
                sa_update(OrgUserModel)
                .where(OrgUserModel.id == int(user_id))
                .values(permissions=permission_enums, updated_at=utcnow())
            )
            await session.execute(stmt)
            await session.flush()
            return True

    async def change_status(self, user_id: int, status: str) -> bool:
        async with self._get_session() as session:
            status_enum = OrgUserStatusEnum(status)
            stmt = (
                sa_update(OrgUserModel)
                .where(OrgUserModel.id == int(user_id))
                .values(status=status_enum, updated_at=utcnow())
            )
            await session.execute(stmt)
            await session.flush()
            return True

    async def count_users_by_role(
        self,
        role: OrgUserRoleEnum,
        organization_id: int,
    ) -> int:
        async with self._get_session() as session:
            stmt = select(func.count(OrgUserModel.id)).where(
                and_(
                    OrgUserModel.role == role,
                    OrgUserModel.organization_id == organization_id,
                    OrgUserModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            return result.scalar() or 0

    async def count_users_by_status(
        self,
        status: OrgUserStatusEnum,
        organization_id: int,
    ) -> int:
        async with self._get_session() as session:
            stmt = select(func.count(OrgUserModel.id)).where(
                and_(
                    OrgUserModel.status == status,
                    OrgUserModel.organization_id == organization_id,
                    OrgUserModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            return result.scalar() or 0

    # ------------------ Account status -------------
    async def activate(self, user_id: int) -> Optional[OrgUser]:
        async with self._get_session() as session:
            stmt = (
                sa_update(OrgUserModel)
                .where(OrgUserModel.id == int(user_id))
                .values(
                    is_active=True, status=OrgUserStatusEnum.ACTIVE, updated_at=utcnow()
                )
            )
            await session.execute(stmt)
            await session.flush()
            return await self.get_by_id(user_id)

    async def deactivate(self, user_id: int) -> Optional[OrgUser]:
        async with self._get_session() as session:
            stmt = (
                sa_update(OrgUserModel)
                .where(OrgUserModel.id == int(user_id))
                .values(
                    is_active=False,
                    status=OrgUserStatusEnum.INACTIVE,
                    updated_at=utcnow(),
                )
            )
            await session.execute(stmt)
            await session.flush()
            return await self.get_by_id(user_id)

    # ------------------ Bulk -----------------------
    async def create_bulk(self, entities: List[OrgUser]) -> List[Optional[OrgUser]]:
        async with self._get_session() as session:
            models = [OrgUserMapper.to_model(entity) for entity in entities]
            session.add_all(models)
            await session.flush()

            # Refresh all models to get their IDs
            for model in models:
                await session.refresh(model)

            return [OrgUserMapper.to_domain(model) for model in models]

    # ------------------- Exists checks --------------
    async def exists_any(
        self,
        filters: Union[OrgUserFilters, List[OrgUserFilters]],
    ) -> bool:
        async with self._get_session() as session:
            user = await self.get_by_any(filters, limit_one=True)
            return user is not None

    async def exists_by_email(
        self,
        email: EmailStr,
        organization_id: int,
        exclude_user_id: Optional[int] = None,
    ) -> bool:
        async with self._get_session() as session:
            conditions = [
                OrgUserModel.email == email,
                OrgUserModel.organization_id == organization_id,
                OrgUserModel.deleted_at.is_(None),
            ]

            if exclude_user_id:
                conditions.append(OrgUserModel.id != exclude_user_id)

            # Use select with exists() subquery
            stmt = select(select(OrgUserModel.id).where(and_(*conditions)).exists())
            result = await session.execute(stmt)
            return result.scalar() or False

    async def exists_by_username(
        self,
        username: str,
        organization_id: int,
        exclude_user_id: Optional[int] = None,
    ) -> bool:
        async with self._get_session() as session:
            conditions = [
                OrgUserModel.username == username,
                OrgUserModel.organization_id == organization_id,
                OrgUserModel.deleted_at.is_(None),
            ]

            if exclude_user_id is not None:
                conditions.append(OrgUserModel.id != exclude_user_id)

            # Use select with exists() subquery
            stmt = select(select(OrgUserModel.id).where(and_(*conditions)).exists())
            result = await session.execute(stmt)
            return result.scalar() or False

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
        async with self._get_session() as session:
            # Build base query
            base_conditions = [
                OrgUserModel.organization_id == organization_id,
                OrgUserModel.deleted_at.is_(None),
            ]

            # Add search
            if search:
                search_condition = or_(
                    OrgUserModel.name.ilike(f"%{search}%"),
                    OrgUserModel.email.ilike(f"%{search}%"),
                    OrgUserModel.username.ilike(f"%{search}%"),
                )
                base_conditions.append(search_condition)

            # Add filters
            filter_conditions = self._build_filter(filters)
            if filter_conditions:
                base_conditions.extend(filter_conditions)

            # Count query
            count_stmt = select(func.count(OrgUserModel.id)).where(
                and_(*base_conditions)
            )
            count_result = await session.execute(count_stmt)
            total = count_result.scalar() or 0

            # Data query
            query = (
                select(OrgUserModel)
                .options(
                    joinedload(OrgUserModel.organization),
                    joinedload(OrgUserModel.created_by_admin),
                )
                .where(and_(*base_conditions))
            )

            # Sorting
            if sort_by and hasattr(OrgUserModel, sort_by):
                sort_column = getattr(OrgUserModel, sort_by)
                if sort_order == "desc":
                    query = query.order_by(desc(sort_column))
                else:
                    query = query.order_by(asc(sort_column))
            else:
                query = query.order_by(desc(OrgUserModel.created_at))

            # Pagination
            if page and page_size:
                offset = (page - 1) * page_size
                query = query.offset(offset).limit(page_size)

            result = await session.execute(query)
            models = result.scalars().unique().all()
            return [OrgUserMapper.to_domain(model) for model in models], total

    # ------------------- Organization-specific methods --------------
    async def get_by_organization_and_role(
        self,
        organization_id: int,
        role: OrgUserRoleEnum,
    ) -> List[OrgUser]:
        async with self._get_session() as session:
            stmt = select(OrgUserModel).where(
                and_(
                    OrgUserModel.organization_id == organization_id,
                    OrgUserModel.role == role,
                    OrgUserModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            models = result.unique().scalars().all()
            return [OrgUserMapper.to_domain(model) for model in models]

    async def get_by_organization_and_status(
        self,
        organization_id: int,
        status: OrgUserStatusEnum,
    ) -> List[OrgUser]:
        async with self._get_session() as session:
            stmt = select(OrgUserModel).where(
                and_(
                    OrgUserModel.organization_id == organization_id,
                    OrgUserModel.status == status,
                    OrgUserModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            models = result.scalars().all()
            return [OrgUserMapper.to_domain(model) for model in models]

    async def get_by_organization_and_permission(
        self,
        organization_id: int,
        permission: OrgUserPermissionEnum,
    ) -> List[OrgUser]:
        async with self._get_session() as session:
            stmt = select(OrgUserModel).where(
                and_(
                    OrgUserModel.organization_id == organization_id,
                    OrgUserModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            models = result.scalars().all()

            # Filter by permission manually since permissions are stored as array
            filtered_models = [
                model for model in models if permission in (model.permissions or [])
            ]
            return [OrgUserMapper.to_domain(model) for model in filtered_models]


def utcnow() -> datetime:
    """Return current UTC time with timezone info."""
    return datetime.now(timezone.utc)
