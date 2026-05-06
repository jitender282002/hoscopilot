from __future__ import annotations

from abc import ABC
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncIterator
from typing import List, Optional, Union, Tuple
from urllib.parse import quote_plus

from pydantic import EmailStr
from sqlalchemy import and_, func, or_, select, update as sa_update, asc, desc
from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.application.admin_users.dto.request.filters import AdminUserFilters
from app.core.security import Argon2PasswordService, JWTService
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.interfaces import (
    AdminUserRepository,
    AdminUserReader,
    AdminUserWriter,
    AdminUserStatusManager,
    AdminUserValidator,
)
from app.domain.admin_users.exceptions import AdminNotFoundError
from app.domain.enums import AdminRoleEnum
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.infrastructure.admin_users.mapper import AdminUserMapper
from app.core.constants import ADMIN_PASSWORD_RESET_PATH
from app.infrastructure.db.models.admin_user import AdminUserModel
from app.infrastructure.db.unit_of_work import get_current_session, UnitOfWork


class AdminUserRepositoryImpl(
    AdminUserRepository,
    AdminUserReader,
    AdminUserWriter,
    AdminUserStatusManager,
    AdminUserValidator,
    ABC,
):
    """Implementation of AdminUserRepository using async session factory for session management."""

    def __init__(
        self,
        unit_of_work: "UnitOfWork",
        password_service: Argon2PasswordService,
        jwt_service: JWTService,
    ) -> None:
        """Initialize repository with unit of work and password service.

        Args:
            unit_of_work: Unit of Work for transaction and event management
            password_service: DI-provided password service (must expose hash_password and verify_password)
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
            # Use existing session from UoW context
            yield session
        else:
            # ERROR: No active UoW context - this is a programming error
            raise RuntimeError(
                "Repository method called outside of Unit of Work context. "
                "All repository operations must be performed within a UoW context manager."
            )

    # -------------------------------------------
    # Helper
    # -------------------------------------------
    @staticmethod
    def _build_filter(filters: AdminUserFilters):
        data = filters.model_dump(exclude_none=True)

        filter_conditions = [
            getattr(AdminUserModel, field) == value for field, value in data.items()
        ]

        # Always exclude soft-deleted records unless explicitly requested
        filter_conditions.append(AdminUserModel.deleted_at.is_(None))

        return filter_conditions

    async def create(self, user: AdminUser) -> AdminUser:
        async with self._get_session() as session:
            model = AdminUserMapper.to_model(user)
            session.add(model)
            await session.flush()
            return AdminUserMapper.to_domain(model)

    async def create_bulk(self, entities: List[AdminUser]) -> List[Optional[AdminUser]]:
        async with self._get_session() as session:
            models = [AdminUserMapper.to_model(entity) for entity in entities]
            session.add_all(models)
            await session.flush()
            return [AdminUserMapper.to_domain(model) for model in models]

    async def update(self, user: AdminUser) -> AdminUser:
        async with self._get_session() as session:
            stmt = (
                sa_update(AdminUserModel)
                .where(AdminUserModel.id == user.id)
                .values(
                    name=user.name,
                    email=user.email.value,
                    username=user.username.value,
                    password=user.password.value,  # Extract string value from HashedPassword
                    role=user.role,
                    is_active=user.is_active,
                    last_login_at=user.last_login_at,
                    updated_at=datetime.now(timezone.utc),
                    deleted_at=user.deleted_at,
                    deleted_by_admin_id=user.deleted_by_admin_id,
                    restored_at=user.restored_at,
                    restored_by_admin_id=user.restored_by_admin_id,
                )
                .returning(AdminUserModel)
            )

            result = await session.execute(stmt)
            model = result.unique().scalar_one_or_none()

            if not model:
                raise AdminNotFoundError(admin_id=user.id)

            await session.flush()

            return AdminUserMapper.to_domain(model)

    async def save(self, entity: AdminUser) -> AdminUser:
        """Save a single entity (create or update)."""
        if entity.id is None:
            return await self.create(entity)
        else:
            return await self.update(entity)

    async def change_password(
        self,
        user_id: int,
        new_password: HashedPassword,
    ) -> bool:
        entity = await self.get_by_id(user_id)
        if not entity:
            return False

        user, event = entity.change_password(new_password=new_password)
        updated_user = await self.update(user)
        return updated_user is not None

    async def change_role(self, user_id: int, role: AdminRoleEnum) -> bool:
        entity = await self.get_by_id(user_id)
        if not entity:
            return False

        updated = entity.change_role(role)
        return await self.update(updated) is not None

    async def activate(self, user_id: int):
        entity = await self.get_by_id(user_id)
        if not entity:
            return None  # Or raise NotFound
        return await self.update(entity)

    async def deactivate(self, user_id: int):
        entity = await self.get_by_id(user_id)
        if not entity:
            return None
        return await self.update(entity.deactivate())

    async def soft_delete(self, user_id: int):
        entity = await self.get_by_id(user_id)
        if not entity:
            return None
        return await self.update(entity.soft_delete())

    async def restore(self, user_id: int):
        entity = await self.get_by_id_including_deleted(
            user_id
        )  # Need to fetch deleted
        if not entity:
            return None
        return await self.update(entity.restore())

    async def delete(self, user_id: int) -> bool:
        """Safely delete the DB model by id (works with ORM model)."""
        async with self._get_session() as session:
            stmt = select(AdminUserModel).where(AdminUserModel.id == user_id)
            model = await session.scalar(stmt)
            if not model:
                return False

            await session.delete(model)
            await session.flush()
            return True

    async def get_by_any(
        self,
        identifier: Union[int, EmailStr, str],
    ) -> Optional[AdminUser]:
        """Get user by ID, email, or username."""
        if isinstance(identifier, EmailStr) and "@" in identifier:
            return await self.get_by_email(identifier)
        else:
            user = await self.get_by_username(str(identifier))

            return user

    async def bulk_exists_by_emails_usernames(
        self, emails: List[str], usernames: List[str]
    ) -> tuple[set[str], set[str]]:
        """Efficiently check existence of multiple emails and usernames in single query."""
        async with self._get_session() as session:
            from sqlalchemy import or_

            # Single query for both emails and usernames
            stmt = select(AdminUserModel.email, AdminUserModel.username).where(
                or_(
                    AdminUserModel.email.in_(emails),
                    AdminUserModel.username.in_(usernames),
                )
            )

            result = await session.execute(stmt)
            rows = result.all()

            existing_emails = {row.email for row in rows if row.email}
            existing_usernames = {row.username for row in rows if row.username}

            return existing_emails, existing_usernames

    async def _get_by_filters(
        self,
        filters: Union[AdminUserFilters, List[AdminUserFilters]],
        limit_one: bool,
    ) -> AdminUser | None | List[AdminUser]:
        async with self._get_session() as session:
            filter_list = filters if isinstance(filters, list) else [filters]

            groups = [and_(*self._build_filter(f)) for f in filter_list]

            stmt = select(AdminUserModel).where(or_(*groups))

            if limit_one:
                stmt = stmt.limit(1)
                model = await session.scalar(stmt)
                return AdminUserMapper.to_domain(model) if model else None

            models = (await session.scalars(stmt)).unique().all()
            return [AdminUserMapper.to_domain(m) for m in models]

    async def get_by_id(self, user_id: int) -> Optional[AdminUser]:
        """Get admin by ID with soft delete filter."""
        async with self._get_session() as session:
            stmt = select(AdminUserModel).where(
                AdminUserModel.id == user_id, AdminUserModel.deleted_at.is_(None)
            )
            model = await session.scalar(stmt)
            return AdminUserMapper.to_domain(model) if model else None

    async def get_by_id_including_deleted(self, user_id: int) -> Optional[AdminUser]:
        """Get admin by ID including soft-deleted records (for restore operations)."""
        async with self._get_session() as session:
            stmt = select(AdminUserModel).where(AdminUserModel.id == user_id)
            model = await session.scalar(stmt)
            return AdminUserMapper.to_domain(model) if model else None

    async def get_by_email(self, email: EmailStr) -> Optional[AdminUser]:
        """Get admin by email - delegates to optimized method."""
        return await self.get_by_email_or_username(str(email))

    async def get_by_email_or_username(self, identifier: str) -> Optional[AdminUser]:
        """Get admin by email or username with case-insensitive search."""
        async with self._get_session() as session:
            # Try email first (case-insensitive) - most login identifiers are emails
            stmt = select(AdminUserModel).where(
                func.lower(AdminUserModel.email) == identifier.lower(),
                AdminUserModel.deleted_at.is_(None),
            )
            model = await session.scalar(stmt)
            if model:
                return AdminUserMapper.to_domain(model)

            # If not found by email, try username (case-insensitive)
            stmt = select(AdminUserModel).where(
                func.lower(AdminUserModel.username) == identifier.lower(),
                AdminUserModel.deleted_at.is_(None),
            )
            model = await session.scalar(stmt)
            return AdminUserMapper.to_domain(model) if model else None

    async def get_by_name(self, name: str) -> Optional[AdminUser]:
        """Get admin by name with case-insensitive search."""
        async with self._get_session() as session:
            stmt = select(AdminUserModel).where(
                func.lower(AdminUserModel.name) == name.lower(),
                AdminUserModel.deleted_at.is_(None),
            )
            model = await session.scalar(stmt)
            return AdminUserMapper.to_domain(model) if model else None

    async def get_by_username(self, username: str) -> Optional[AdminUser]:
        """Get admin by username - delegates to optimized method."""
        return await self.get_by_email_or_username(username)

    async def list_all(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[AdminUserFilters] = None,
    ) -> List[AdminUser]:
        """List all admin users with optional filters and pagination."""
        async with self._get_session() as session:
            stmt = select(AdminUserModel).options(
                selectinload(AdminUserModel.audit_logs),
                joinedload(AdminUserModel.created_by_admin),
            )

            # Apply filters if provided
            if filters:
                filter_conditions = self._build_filter(filters)
                if filter_conditions:
                    stmt = stmt.where(and_(*filter_conditions))

            # Apply pagination
            stmt = stmt.offset(skip).limit(limit)
            stmt = stmt.order_by(AdminUserModel.created_at.desc())

            result = await session.execute(stmt)
            models = result.scalars().all()

            return [AdminUserMapper.to_domain(model) for model in models]

    async def exists_any(
        self,
        identifier: Union[int, EmailStr, str],
    ) -> bool:
        """Check if user exists by ID, email, or username."""
        if isinstance(identifier, int):
            return await self.exists_by_id(identifier)
        elif isinstance(identifier, EmailStr) and "@" in identifier:
            return await self.exists_by_email(identifier)
        else:
            # Try username first, then name
            return await self.exists_by_username(
                str(identifier)
            ) or await self.exists_by_name(str(identifier))

    async def _exists_by_filters(
        self,
        filters: Union[AdminUserFilters, List[AdminUserFilters]],
    ) -> bool:
        async with self._get_session() as session:
            filter_list = filters if isinstance(filters, list) else [filters]

            groups = [
                and_(*self._build_filter(f))  # build AND group for each filter
                for f in filter_list
            ]

            stmt = select(func.exists().where(or_(*groups)))
            return bool(await session.scalar(stmt))

    async def exists_by_id(self, user_id: int) -> bool:
        async with self._get_session() as session:
            stmt = select(
                func.exists().where(
                    AdminUserModel.id == user_id, AdminUserModel.deleted_at.is_(None)
                )
            )
            return bool(await session.scalar(stmt))

    async def exists_by_email(self, email: EmailStr) -> bool:
        async with self._get_session() as session:
            stmt = select(
                func.exists().where(
                    func.lower(AdminUserModel.email) == str(email).lower(),
                    AdminUserModel.deleted_at.is_(None),
                )
            )
            return bool(await session.scalar(stmt))

    async def exists_by_name(self, name: str) -> bool:
        async with self._get_session() as session:
            stmt = select(
                func.exists().where(
                    func.lower(AdminUserModel.name) == name.lower(),
                    AdminUserModel.deleted_at.is_(None),
                )
            )
            return bool(await session.scalar(stmt))

    async def exists_by_username(self, username: str) -> bool:
        async with self._get_session() as session:
            stmt = select(
                func.exists().where(
                    func.lower(AdminUserModel.username) == username.lower(),
                    AdminUserModel.deleted_at.is_(None),
                )
            )
            return bool(await session.scalar(stmt))

    async def list_with_filters(
        self,
        filters: AdminUserFilters,
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[AdminUser], int]:
        """List admin users with filters and return total count."""
        async with self._get_session() as session:
            # Build base query
            base_stmt = select(AdminUserModel).options(
                selectinload(AdminUserModel.audit_logs),
                joinedload(AdminUserModel.created_by_admin),
            )

            # Apply filters
            filter_conditions = self._build_filter(filters)
            if filter_conditions:
                base_stmt = base_stmt.where(and_(*filter_conditions))

            # Get total count
            count_stmt = select(func.count()).select_from(base_stmt.subquery())
            total = await session.scalar(count_stmt)

            # Apply pagination and ordering
            stmt = base_stmt.offset(skip).limit(limit)
            stmt = stmt.order_by(AdminUserModel.created_at.desc())

            result = await session.execute(stmt)
            models = result.scalars().all()

            users = [AdminUserMapper.to_domain(model) for model in models]
            return users, total or 0

    async def list(self, page: int, page_size: int) -> tuple[List[AdminUser], int]:
        async with self._get_session() as session:
            offset = (page - 1) * page_size

            stmt = (
                select(AdminUserModel)
                .where(AdminUserModel.deleted_at.is_(None))
                .offset(offset)
                .limit(page_size)
            )

            result = await session.execute(stmt)
            models = result.unique().scalars().all()

            return [AdminUserMapper.to_domain(m) for m in models], len(models)

    async def count_admins_by_role(self, role: AdminRoleEnum) -> int:
        async with self._get_session() as session:
            """Count the number of admins with a specific role."""
            stmt = select(func.count(AdminUserModel.id)).where(
                AdminUserModel.role == role, AdminUserModel.deleted_at.is_(None)
            )
            result = await session.execute(stmt)
            return result.scalar() or 0

    from typing import List, Optional

    async def get_admin_users_paginated(
        self,
        page: Optional[int],
        page_size: Optional[int],
        search: Optional[str],
        filters: AdminUserFilters,
        sort_by: Optional[str],
        sort_order: Optional[str],
    ) -> tuple[List[AdminUser], int]:
        async with self._get_session() as session:
            # ---------- Defaults ----------
            page = page or 1
            page_size = page_size or 100
            sort_by = sort_by or "id"
            sort_order = sort_order or "desc"
            offset = (page - 1) * page_size

            # ---------- Validate sort field ----------
            if not hasattr(AdminUserModel, sort_by):
                raise ValueError(f"Invalid sort column: {sort_by}")

            column = getattr(AdminUserModel, sort_by)
            order = asc(column) if sort_order.lower() == "asc" else desc(column)

            # ---------- Base Queries ----------
            stmt = (
                select(AdminUserModel)
                # .options(selectinload(AdminUserModel.role))
            )
            count_stmt = select(func.count(AdminUserModel.id))

            # ---------- Filters ----------
            # ---------- Filters ----------
            # Extract specially handled filters
            email_filter = None
            username_filter = None

            if filters:
                # We need to process filters but treat email and username specially for partial match
                # if they are set in the filters object
                if filters.email:
                    email_filter = filters.email
                    filters.email = None  # Remove from exact match builder

                if filters.username:
                    username_filter = filters.username
                    filters.username = None  # Remove from exact match builder

                conditions = self._build_filter(filters)
                stmt = stmt.where(*conditions)
                count_stmt = count_stmt.where(*conditions)

                # Apply partial match filters
                if email_filter:
                    stmt = stmt.where(AdminUserModel.email.ilike(f"%{email_filter}%"))
                    count_stmt = count_stmt.where(
                        AdminUserModel.email.ilike(f"%{email_filter}%")
                    )
                    # Restore for caller consistency if needed, though filters is by value/ref?
                    # It's a Pydantic model passed by reference but modifying it here
                    # might be side-effecty but acceptable for this scope.

                if username_filter:
                    stmt = stmt.where(
                        AdminUserModel.username.ilike(f"%{username_filter}%")
                    )
                    count_stmt = count_stmt.where(
                        AdminUserModel.username.ilike(f"%{username_filter}%")
                    )

            # ---------- Search ----------
            if search:
                pattern = f"%{search}%"
                search_filter = or_(
                    AdminUserModel.name.ilike(pattern),
                    AdminUserModel.email.ilike(pattern),
                    AdminUserModel.username.ilike(pattern),
                )
                stmt = stmt.where(search_filter)
                count_stmt = count_stmt.where(search_filter)

            # ---------- Pagination ----------
            stmt = stmt.order_by(order).offset(offset).limit(page_size)

            # ---------- Execute ----------
            total = await session.scalar(count_stmt)
            result = await session.execute(stmt)
            models = result.unique().scalars().all()

            return [AdminUserMapper.to_domain(m) for m in models], total

    async def generate_reset_link(self, admin: AdminUser) -> str:
        """
        Use the injected jwt_service to generate a reset token.
        Be lenient about method name: JWTService may expose generate_reset_token or create_token.
        """
        from app.core.models.token import TokenType

        # strict strict usage of JWTService
        token = self._jwt_service.create_token(
            subject={
                "sub": str(admin.id),
                "role": admin.role.value,
                "user_type": "admin",
                "email": str(admin.email),
            },
            token_type=TokenType.PASSWORD_RESET,
            expires_in=3600,
        )

        encoded_token = quote_plus(token)

        # Try to use settings for the base URL, fallback to default if not available
        try:
            from app.core.config import get_settings

            settings = get_settings()
            base_url = settings.FRONTEND_URL
        except ImportError:
            base_url = "https://acuron.ai"

        return f"{base_url}{ADMIN_PASSWORD_RESET_PATH}?token={encoded_token}"

    async def verify_credentials(
        self, identifier: str, password: str
    ) -> Optional[AdminUser]:
        """Verify credentials with optimized column fetching (handles both email and username)."""
        async with self._get_session() as session:
            # Try email first (case-insensitive)
            stmt = select(
                AdminUserModel.id, AdminUserModel.email, AdminUserModel.password
            ).where(
                func.lower(AdminUserModel.email) == identifier.lower(),
                AdminUserModel.deleted_at.is_(None),
            )
            result = await session.execute(stmt)
            row = result.first()

            if not row:
                # Try username if not found by email
                stmt = select(
                    AdminUserModel.id, AdminUserModel.email, AdminUserModel.password
                ).where(
                    func.lower(AdminUserModel.username) == identifier.lower(),
                    AdminUserModel.deleted_at.is_(None),
                )
                result = await session.execute(stmt)
                row = result.first()

            if not row:
                return None

            # Only verify password if user exists
            if not self._password_service.verify(password, row.password):
                return None

            # Fetch full user data only if credentials are valid
            return await self.get_by_email(row.email)

    async def revoke_all_sessions(self, user_id: int) -> bool:
        """
        Revoke all active sessions for a user.

        This implementation invalidates all tokens for the user using the JWT service.
        This includes:
        - Adding user ID and timestamp to the token blacklist (min_iat)

        Args:
            user_id: ID of the user whose sessions should be revoked

        Returns:
            bool: True if sessions were successfully revoked
        """
        return await self._jwt_service.invalidate_user_tokens(str(user_id))

    def _build_query(
        self,
        user_id: Optional[str] = None,
        email: Optional[str] = None,
        username: Optional[str] = None,
        role: Optional[str] = None,
    ):
        query = select(AdminUserModel)

        if user_id:
            query = query.where(AdminUserModel.id == user_id)
        if email:
            query = query.where(AdminUserModel.email == email)
        if username:
            query = query.where(AdminUserModel.username.ilike(f"%{username}%"))
        if role:
            query = query.where(AdminUserModel.role == AdminRoleEnum(role))

        return query
