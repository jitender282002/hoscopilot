"""Organization Memberships Infrastructure Repository Implementation."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator
from typing import List, Optional, Tuple

from sqlalchemy import select, update, delete, func
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.org_memberships.entities import (
    OrganizationMembership,
    MembershipRole,
    MembershipStatus,
)
from app.domain.org_memberships.exceptions import (
    OrgMembershipNotFoundError,
    OrgMembershipAlreadyExistsError,
    OrgUserNotFoundError,
    OrganizationNotFoundError,
)
from app.domain.org_memberships.interfaces import OrgMembershipRepository
from app.infrastructure.db.models.org_membership import OrgMembershipModel
from app.infrastructure.db.models.org_user import OrgUserModel
from app.infrastructure.db.models.organization import OrganizationModel
from app.infrastructure.db.unit_of_work import get_current_session
from app.infrastructure.org_memberships.mappers import OrgMembershipMapper


class OrgMembershipRepositoryImpl(OrgMembershipRepository):
    """Implementation of organization membership repository."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        """Initialize repository with session factory.

        Args:
            session_factory: Factory for creating async database sessions
        """
        self._session_factory = session_factory

    @asynccontextmanager
    async def _get_session(self) -> AsyncIterator[AsyncSession]:
        """Get session from context or create a new one."""
        session = get_current_session()
        if session:
            yield session
        else:
            async with self._session_factory() as session:
                yield session

    async def get_by_id(self, membership_id: int) -> Optional[OrganizationMembership]:
        """Get a membership by ID."""
        async with self._get_session() as session:
            stmt = select(OrgMembershipModel).where(OrgMembershipModel.id == membership_id)
            result = await session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                return OrgMembershipMapper.to_domain(model)
            return None

    async def get_by_org_user_and_org(self, org_user_id: int, organization_id: int) -> Optional[OrganizationMembership]:
        """Get a membership by org user and organization."""
        async with self._get_session() as session:
            stmt = select(OrgMembershipModel).where(
                OrgMembershipModel.org_user_id == org_user_id,
                OrgMembershipModel.organization_id == organization_id
            )
            result = await session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                return OrgMembershipMapper.to_domain(model)
            return None

    async def get_by_organization(self, organization_id: int) -> List[OrganizationMembership]:
        """Get all memberships for an organization."""
        async with self._get_session() as session:
            stmt = select(OrgMembershipModel).where(OrgMembershipModel.organization_id == organization_id)
            result = await session.execute(stmt)
            models = result.scalars().all()

            return [OrgMembershipMapper.to_domain(model) for model in models]

    async def get_by_org_user(self, org_user_id: int) -> List[OrganizationMembership]:
        """Get all memberships for an org user."""
        async with self._get_session() as session:
            stmt = select(OrgMembershipModel).where(OrgMembershipModel.org_user_id == org_user_id)
            result = await session.execute(stmt)
            models = result.scalars().all()

            return [OrgMembershipMapper.to_domain(model) for model in models]

    async def get_active_memberships(self, organization_id: int) -> List[OrganizationMembership]:
        """Get all active memberships for an organization."""
        async with self._get_session() as session:
            stmt = select(OrgMembershipModel).where(
                OrgMembershipModel.organization_id == organization_id,
                OrgMembershipModel.is_active == True
            )
            result = await session.execute(stmt)
            models = result.scalars().all()

            return [OrgMembershipMapper.to_domain(model) for model in models]

    async def create(self, membership: OrganizationMembership) -> OrganizationMembership:
        """Create a new organization membership."""
        async with self._get_session() as session:

            # Validate org user exists
            if not await self.validate_org_user_exists(membership.org_user_id):
                raise OrgUserNotFoundError(membership.org_user_id)

            # Validate organization exists
            if not await self.validate_organization_exists(membership.organization_id):
                raise OrganizationNotFoundError(membership.organization_id)

            # Check if membership already exists
            if await self.exists_by_org_user_and_org(membership.org_user_id, membership.organization_id):
                raise OrgMembershipAlreadyExistsError(membership.org_user_id, membership.organization_id)

            model = OrgMembershipMapper.to_model(membership)
            session.add(model)
            await session.flush()

            return OrgMembershipMapper.to_domain(model)

    async def update(self, membership: OrganizationMembership) -> OrganizationMembership:
        """Update an existing organization membership."""
        async with self._get_session() as session:
            stmt = update(OrgMembershipModel).where(
                OrgMembershipModel.id == membership.id
            ).values(
                role=membership.role.value,
                is_active=(membership.status == MembershipStatus.ACTIVE),
                accepted_at=membership.joined_at if membership.status == MembershipStatus.ACTIVE else None,
            )

            result = await session.execute(stmt)
            if result.rowcount == 0:
                raise OrgMembershipNotFoundError(membership.id)

            return await self.get_by_id(membership.id)  # Return updated entity

    async def delete(self, membership_id: int) -> bool:
        """Delete an organization membership by ID."""
        async with self._get_session() as session:
            stmt = delete(OrgMembershipModel).where(OrgMembershipModel.id == membership_id)
            result = await session.execute(stmt)
            return result.rowcount > 0

    async def exists_by_org_user_and_org(self, org_user_id: int, organization_id: int) -> bool:
        """Check if a membership exists for org user and organization."""
        return await self.get_by_org_user_and_org(org_user_id, organization_id) is not None

    async def validate_membership_uniqueness(
        self,
        org_user_id: int,
        organization_id: int,
        exclude_id: Optional[int] = None
    ) -> bool:
        """Validate that a membership is unique for org user and organization."""
        membership = await self.get_by_org_user_and_org(org_user_id, organization_id)
        return membership is None or (exclude_id and membership.id == exclude_id)

    async def validate_org_user_exists(self, org_user_id: int) -> bool:
        """Validate that an org user exists."""
        async with self._get_session() as session:
            stmt = select(OrgUserModel).where(OrgUserModel.id == org_user_id)
            result = await session.execute(stmt)
            return result.scalar_one_or_none() is not None

    async def validate_organization_exists(self, organization_id: int) -> bool:
        """Validate that an organization exists."""
        async with self._get_session() as session:
            stmt = select(OrganizationModel).where(OrganizationModel.id == organization_id)
            result = await session.execute(stmt)
            return result.scalar_one_or_none() is not None

    async def list_all(
        self,
        page: int = 1,
        limit: int = 20,
        organization_id: Optional[int] = None,
        role: Optional[MembershipRole] = None,
        status: Optional[MembershipStatus] = None,
    ) -> Tuple[List[OrganizationMembership], int]:
        """List all memberships with pagination and filtering."""
        async with self._get_session() as session:
            # Build query
            stmt = select(OrgMembershipModel)
            count_stmt = select(func.count(OrgMembershipModel.id))

            if organization_id:
                stmt = stmt.where(OrgMembershipModel.organization_id == organization_id)
                count_stmt = count_stmt.where(OrgMembershipModel.organization_id == organization_id)

            if role:
                stmt = stmt.where(OrgMembershipModel.role == role.value)
                count_stmt = count_stmt.where(OrgMembershipModel.role == role.value)

            if status:
                is_active = status == MembershipStatus.ACTIVE
                stmt = stmt.where(OrgMembershipModel.is_active == is_active)
                count_stmt = count_stmt.where(OrgMembershipModel.is_active == is_active)

            # Get total count
            count_result = await session.execute(count_stmt)
            total = count_result.scalar() or 0

            # Apply pagination
            offset = (page - 1) * limit
            stmt = stmt.offset(offset).limit(limit)

            result = await session.execute(stmt)
            models = result.scalars().all()

            memberships = [OrgMembershipMapper.to_domain(model) for model in models]
            return memberships, total

    async def get_membership_count(self, organization_id: int) -> int:
        """Get total membership count for an organization."""
        async with self._get_session() as session:
            stmt = select(func.count(OrgMembershipModel.id)).where(
                OrgMembershipModel.organization_id == organization_id
            )
            result = await session.execute(stmt)
            return result.scalar() or 0

    async def get_active_membership_count(self, organization_id: int) -> int:
        """Get active membership count for an organization."""
        async with self._get_session() as session:
            stmt = select(func.count(OrgMembershipModel.id)).where(
                OrgMembershipModel.organization_id == organization_id,
                OrgMembershipModel.is_active == True
            )
            result = await session.execute(stmt)
            return result.scalar() or 0

    async def get_roles(self) -> List[MembershipRole]:
        """Get all available membership roles."""
        return list(MembershipRole)

    async def get_statuses(self) -> List[MembershipStatus]:
        """Get all available membership statuses."""
        return list(MembershipStatus)
