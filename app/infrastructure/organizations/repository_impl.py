from __future__ import annotations

from abc import ABC
from contextlib import asynccontextmanager
from typing import AsyncIterator
from typing import List, Optional

from sqlalchemy import select, and_, or_, func
from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import selectinload

from app.application.organizations.dto.request.filters import OrganizationFilters
from app.domain.enums import OrganizationStatusEnum
from app.domain.organizations.exceptions import OrganizationNotFoundError
from app.domain.organizations.entities import Organization
from app.domain.organizations.interfaces import OrganizationRepository
from app.infrastructure.db.models.organization import OrganizationModel
from app.infrastructure.db.unit_of_work import get_current_session, UnitOfWork
from app.infrastructure.organizations.mapper import OrganizationMapper


class OrganizationRepositoryImpl(OrganizationRepository, ABC):
    """Implementation of OrganizationRepository using async session factory for session management."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
    ) -> None:
        """Initialize repository with unit of work.

        Args:
            unit_of_work: Unit of Work for transaction and event management
        """
        self.unit_of_work = unit_of_work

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
    def _build_filter(filters: OrganizationFilters):
        data = filters.model_dump(exclude_none=True)

        filter_conditions = [
            getattr(OrganizationModel, field) == value for field, value in data.items()
        ]

        # Always exclude soft-deleted records unless explicitly requested
        filter_conditions.append(OrganizationModel.deleted_at.is_(None))

        return filter_conditions

    def _base_query(self):
        """Return base query with eager loading options."""
        return select(OrganizationModel).options(
            selectinload(OrganizationModel.org_users),
            selectinload(OrganizationModel.invitations),
        )

    async def _fetch_one(
        self, session: AsyncSession, conditions: list
    ) -> Optional[Organization]:
        """Fetch single organization by conditions."""
        stmt = self._base_query().where(and_(*conditions))
        result = await session.execute(stmt)
        model = result.unique().scalar_one_or_none()
        return OrganizationMapper.to_domain(model)

    async def create(self, organization: Organization) -> Organization:
        """Create a new organization."""
        async with self._get_session() as session:
            model = OrganizationMapper.to_model(organization)
            session.add(model)
            await session.flush()

            # Re-fetch the full model with relationships
            # Re-fetch the full model with relationships
            org_id = model.id
            session.expire(model)
            stmt = self._base_query().where(OrganizationModel.id == org_id)
            stmt = stmt.execution_options(populate_existing=True)
            result = await session.execute(stmt)
            start_model = result.unique().scalar_one()

            return OrganizationMapper.to_domain(start_model)

    async def get_by_id(
        self, org_id: int, include_inactive: bool = False
    ) -> Optional[Organization]:
        """Get organization by ID."""
        async with self._get_session() as session:
            conditions = [
                OrganizationModel.id == org_id,
                OrganizationModel.deleted_at.is_(None),
            ]
            # TODO: Implement include_inactive logic if required by domain
            return await self._fetch_one(session, conditions)

    async def get_by_id_any_status(self, org_id: int) -> Optional[Organization]:
        """Get organization by ID regardless of status (for status transitions)."""
        async with self._get_session() as session:
            conditions = [
                OrganizationModel.id == org_id,
                OrganizationModel.deleted_at.is_(None),
            ]
            return await self._fetch_one(session, conditions)

    async def get_by_id_including_deleted(self, org_id: int) -> Optional[Organization]:
        """Get organization by ID including soft-deleted ones."""
        async with self._get_session() as session:
            # base_query includes eager loading
            stmt = self._base_query().where(OrganizationModel.id == org_id)
            result = await session.execute(stmt)
            model = result.unique().scalar_one_or_none()
            return OrganizationMapper.to_domain(model)

    async def get_by_name(self, name: str) -> Optional[Organization]:
        """Get organization by name."""
        async with self._get_session() as session:
            conditions = [
                OrganizationModel.name == name,
                OrganizationModel.deleted_at.is_(None),
            ]
            return await self._fetch_one(session, conditions)

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        include_inactive: bool = False,
        include_deleted: bool = False,
        status: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        search: Optional[str] = None,
    ) -> List[Organization]:
        """Get all organizations with pagination."""
        async with self._get_session() as session:
            conditions = []

            # Soft delete handling: by default exclude deleted organizations
            if not include_deleted:
                conditions.append(OrganizationModel.deleted_at.is_(None))

            # Status filtering
            if status is not None:
                try:
                    status_enum = OrganizationStatusEnum(status)
                    conditions.append(OrganizationModel.status == status_enum)
                except ValueError:
                    return []

                # Fallback: strict Active filtering if we requested a status but didn't specify inactive handling?
                # The logic from before was: if status provided, append it.
                # Then it appended ACTIVE if include_inactive is False.
                # This seems contradictory if status != ACTIVE.
                # If I ask for PENDING, and include_inactive=False, do I get nothing?
                # Preserving original logic structure for safety, though it looks suspicious.
                if not include_inactive:
                    conditions.append(
                        OrganizationModel.status == OrganizationStatusEnum.ACTIVE
                    )

            # Search filtering
            if search:
                conditions.append(
                    or_(
                        OrganizationModel.name.ilike(f"%{search}%"),
                        OrganizationModel.external_ref.ilike(f"%{search}%"),
                    )
                )

            stmt = (
                select(OrganizationModel)
                .options(
                    selectinload(OrganizationModel.org_users),
                    selectinload(OrganizationModel.ehr_integrations),
                    selectinload(OrganizationModel.invitations),
                )
                .where(and_(*conditions))
            )

            # Dynamic sorting
            sort_attr = getattr(
                OrganizationModel, sort_by, OrganizationModel.created_at
            )
            if sort_order.lower() == "desc":
                stmt = stmt.order_by(sort_attr.desc())
            else:
                stmt = stmt.order_by(sort_attr.asc())

            stmt = stmt.offset(skip).limit(limit)

            result = await session.execute(stmt)
            models = result.unique().scalars().all()
            return [OrganizationMapper.to_domain(model) for model in models]

    async def update(self, organization: Organization) -> Organization:
        """Update organization."""
        async with self._get_session() as session:
            model = await session.get(OrganizationModel, organization.id)
            if not model:
                raise OrganizationNotFoundError(organization.id)

            OrganizationMapper.update_model(model, organization)
            await session.flush()

            # Re-fetch the full model with relationships to ensure fresh state
            # Re-fetch the full model with relationships to ensure fresh state
            org_id = model.id
            session.expire(model)
            stmt = self._base_query().where(OrganizationModel.id == org_id)
            stmt = stmt.execution_options(populate_existing=True)
            result = await session.execute(stmt)
            updated_model = result.unique().scalar_one()

            return OrganizationMapper.to_domain(updated_model)

    async def soft_delete(self, org_id: int) -> bool:
        """Soft delete an organization."""
        async with self._get_session() as session:
            org = await self.get_by_id_any_status(org_id)
            if not org:
                return False

            deleted_org, _ = org.soft_delete()
            await self.update(deleted_org)
            return True

    async def restore(self, org_id: int) -> Optional[Organization]:
        """Restore a soft-deleted organization."""
        async with self._get_session() as session:
            # Need to fetch even deleted organizations
            stmt = self._base_query().where(OrganizationModel.id == org_id)
            result = await session.execute(stmt)
            model = result.unique().scalar_one_or_none()

            if not model:
                return None

            org = OrganizationMapper.to_domain(model)
            if not org.is_deleted:
                return org  # Already active

            restored_org, _ = org.restore()
            return await self.update(restored_org)

    async def delete(self, org_id: int) -> bool:
        """Permanently delete an organization."""
        async with self._get_session() as session:
            model = await session.get(OrganizationModel, org_id)
            if not model:
                return False

            await session.delete(model)
            await session.flush()
            return True

    async def activate(self, org_id: int) -> Optional[Organization]:
        """Activate an organization."""
        org = await self.get_by_id_any_status(org_id)
        if not org:
            return None

        activated_org, _ = org.activate()
        return await self.update(activated_org)

    async def deactivate(self, org_id: int) -> Optional[Organization]:
        """Deactivate an organization."""
        org = await self.get_by_id_any_status(org_id)
        if not org:
            return None

        deactivated_org, _ = org.deactivate()
        return await self.update(deactivated_org)

    async def approve(self, org_id: int) -> Optional[Organization]:
        """Approve a pending organization."""
        org = await self.get_by_id_any_status(org_id)
        if not org:
            return None

        approved_org, _ = org.approve()
        return await self.update(approved_org)

    async def suspend(
        self, org_id: int, reason: Optional[str] = None
    ) -> Optional[Organization]:
        """Suspend an active organization."""
        org = await self.get_by_id_any_status(org_id)
        if not org:
            return None

        suspended_org, _ = org.suspend(reason=reason)
        return await self.update(suspended_org)

    async def reject(
        self, org_id: int, reason: Optional[str] = None
    ) -> Optional[Organization]:
        """Reject a pending organization."""
        org = await self.get_by_id_any_status(org_id)
        if not org:
            return None

        rejected_org, _ = org.reject(reason=reason)
        return await self.update(rejected_org)

    async def exists(self, org_id: int) -> bool:
        """Check if organization exists and is not deleted."""
        async with self._get_session() as session:
            stmt = select(OrganizationModel.id).where(
                and_(
                    OrganizationModel.id == org_id,
                    OrganizationModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            return result.unique().scalar_one_or_none() is not None

    async def exists_by_name(self, name: str) -> bool:
        """Check if organization exists by name."""
        async with self._get_session() as session:
            stmt = select(OrganizationModel.id).where(
                and_(
                    OrganizationModel.name == name,
                    OrganizationModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            return result.unique().scalar_one_or_none() is not None

    async def get_by_external_ref(self, external_ref: str) -> Optional[Organization]:
        """Get organization by external reference."""
        async with self._get_session() as session:
            conditions = [
                OrganizationModel.external_ref == external_ref,
                OrganizationModel.deleted_at.is_(None),
            ]
            return await self._fetch_one(session, conditions)

    async def count(self) -> int:
        """Count total organizations."""
        async with self._get_session() as session:
            stmt = select(OrganizationModel.id).where(
                OrganizationModel.deleted_at.is_(None)
            )
            result = await session.execute(stmt)
            return len(result.scalars().all())

    async def count_active(self) -> int:
        """Count active organizations."""
        async with self._get_session() as session:
            stmt = select(OrganizationModel.id).where(
                and_(
                    OrganizationModel.deleted_at.is_(None),
                    OrganizationModel.status == OrganizationStatusEnum.ACTIVE,
                )
            )
            result = await session.execute(stmt)
            return len(result.scalars().all())

    async def count_by_status(self, status: OrganizationStatusEnum) -> int:
        """Count organizations by status."""
        async with self._get_session() as session:
            stmt = select(OrganizationModel.id).where(
                and_(
                    OrganizationModel.deleted_at.is_(None),
                    OrganizationModel.status == status,
                )
            )
            result = await session.execute(stmt)
            return len(result.scalars().all())

    async def count_with_filters(
        self,
        include_deleted: bool = False,
        status: Optional[str] = None,
        include_inactive: bool = False,
        search: Optional[str] = None,
    ) -> int:
        """Count organizations with the same filters as get_all."""
        async with self._get_session() as session:
            conditions = []

            # Soft delete handling: by default exclude deleted organizations
            if not include_deleted:
                conditions.append(OrganizationModel.deleted_at.is_(None))

            # Status filtering
            if status is not None:
                try:
                    status_enum = OrganizationStatusEnum(status)
                    conditions.append(OrganizationModel.status == status_enum)
                except ValueError:
                    return 0

                # If status provided and include_inactive is False, only count active
                if not include_inactive:
                    conditions.append(
                        OrganizationModel.status == OrganizationStatusEnum.ACTIVE
                    )

            # Search filtering
            if search:
                conditions.append(
                    or_(
                        OrganizationModel.name.ilike(f"%{search}%"),
                        OrganizationModel.external_ref.ilike(f"%{search}%"),
                    )
                )

            stmt = select(func.count(OrganizationModel.id)).where(and_(*conditions))
            result = await session.execute(stmt)
            return result.scalar() or 0

    async def search(
        self,
        query: str,
        filters: OrganizationFilters,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Organization]:
        """Search organizations by query text with filters."""
        async with self._get_session() as session:
            # Build base query
            stmt = (
                select(OrganizationModel)
                .options(
                    selectinload(OrganizationModel.org_users),
                    selectinload(OrganizationModel.ehr_integrations),
                    selectinload(OrganizationModel.invitations),
                )
                .where(OrganizationModel.deleted_at.is_(None))
            )

            # Add search condition
            if query:
                search_condition = or_(
                    OrganizationModel.name.ilike(f"%{query}%"),
                    OrganizationModel.external_ref.ilike(f"%{query}%"),
                )
                stmt = stmt.where(search_condition)

            # Apply filters
            if filters.status:
                stmt = stmt.where(OrganizationModel.status == filters.status)

            if filters.created_by:
                stmt = stmt.where(OrganizationModel.created_by == filters.created_by)

            # Apply pagination
            stmt = stmt.offset(skip).limit(limit)

            # Order by name for consistent results
            stmt = stmt.order_by(OrganizationModel.name)

            result = await session.execute(stmt)
            models = result.unique().scalars().all()
            return [OrganizationMapper.to_domain(model) for model in models]
