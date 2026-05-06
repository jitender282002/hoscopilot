from __future__ import annotations

from abc import ABC
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Dict, Any

from sqlalchemy import select, and_, func, desc, delete
from sqlalchemy.orm import joinedload

from app.domain.dashboard_cache.entities import DashboardCache
from app.domain.dashboard_cache.interfaces import (
    DashboardCacheRepository,
    DashboardCacheReader,
    DashboardCacheWriter,
)
from app.infrastructure.dashboard_cache.mapper import DashboardCacheMapper
from app.infrastructure.db.models.dashboard_cache import DashboardCacheModel
from app.infrastructure.db.unit_of_work import UnitOfWork


class DashboardCacheRepositoryImpl(
    DashboardCacheRepository, DashboardCacheReader, DashboardCacheWriter, ABC
):
    """Implementation of DashboardCacheRepository using Unit of Work for session management."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
    ) -> None:
        """Initialize repository with Unit of Work.

        Args:
            unit_of_work: Unit of Work for transaction management
        """
        self.unit_of_work = unit_of_work

    # -------------------------------------------
    # Writer methods
    # -------------------------------------------
    async def create(self, cache: DashboardCache) -> DashboardCache:
        """Create a new dashboard cache entry."""
        session = self.unit_of_work.session
        model = DashboardCacheMapper.to_model(cache)
        session.add(model)
        await session.flush()
        await session.refresh(model)
        return DashboardCacheMapper.to_domain(model)

    async def update(self, cache: DashboardCache) -> DashboardCache:
        """Update an existing dashboard cache entry."""
        session = self.unit_of_work.session
        stmt = select(DashboardCacheModel).where(DashboardCacheModel.id == cache.id)
        model = await session.scalar(stmt)

        if not model:
            return cache

        # Update fields
        model.widget_key = cache.widget_key
        model.data = cache.data
        model.refreshed_at = cache.refreshed_at

        await session.flush()
        await session.refresh(model)
        return DashboardCacheMapper.to_domain(model)

    async def delete(self, cache_id: int) -> bool:
        """Delete a dashboard cache entry."""
        session = self.unit_of_work.session
        stmt = select(DashboardCacheModel).where(DashboardCacheModel.id == cache_id)
        model = await session.scalar(stmt)

        if not model:
            return False

        await session.delete(model)
        await session.flush()
        return True

    async def delete_by_key(self, widget_key: str, organization_id: int) -> bool:
        """Delete dashboard cache entry by widget key and organization."""
        session = self.unit_of_work.session
        stmt = select(DashboardCacheModel).where(
            and_(
                DashboardCacheModel.widget_key == widget_key,
                DashboardCacheModel.organization_id == organization_id,
            )
        )
        model = await session.scalar(stmt)

        if not model:
            return False

        await session.delete(model)
        await session.flush()
        return True

    async def delete_stale(self, max_age_minutes: int = 60) -> int:
        """Delete all stale cache entries and return count of deleted entries."""
        session = self.unit_of_work.session
        cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=max_age_minutes)

        stmt = delete(DashboardCacheModel).where(
            DashboardCacheModel.refreshed_at < cutoff_time
        )
        result = await session.execute(stmt)
        await session.flush()
        return result.rowcount

    async def cleanup_by_organization(self, organization_id: int) -> int:
        """Clean up all cache entries for an organization and return count."""
        session = self.unit_of_work.session
        stmt = delete(DashboardCacheModel).where(
            DashboardCacheModel.organization_id == organization_id
        )
        result = await session.execute(stmt)
        await session.flush()
        return result.rowcount

    # -------------------------------------------
    # Reader methods
    # -------------------------------------------
    async def get_by_id(self, cache_id: int) -> Optional[DashboardCache]:
        """Get dashboard cache entry by ID."""
        session = self.unit_of_work.session
        stmt = (
            select(DashboardCacheModel)
            .options(joinedload(DashboardCacheModel.organization))
            .where(DashboardCacheModel.id == cache_id)
        )
        result = await session.execute(stmt)
        model = result.unique().scalar_one_or_none()
        return DashboardCacheMapper.to_domain(model)

    async def get_by_key(
        self, widget_key: str, organization_id: int
    ) -> Optional[DashboardCache]:
        """Get dashboard cache entry by widget key and organization."""
        session = self.unit_of_work.session
        stmt = (
            select(DashboardCacheModel)
            .options(joinedload(DashboardCacheModel.organization))
            .where(
                and_(
                    DashboardCacheModel.widget_key == widget_key,
                    DashboardCacheModel.organization_id == organization_id,
                )
            )
        )
        result = await session.execute(stmt)
        model = result.unique().scalar_one_or_none()
        return DashboardCacheMapper.to_domain(model)

    async def list_by_organization(
        self, organization_id: int, skip: int = 0, limit: int = 100
    ) -> List[DashboardCache]:
        """List dashboard cache entries by organization."""
        session = self.unit_of_work.session
        stmt = (
            select(DashboardCacheModel)
            .options(joinedload(DashboardCacheModel.organization))
            .where(DashboardCacheModel.organization_id == organization_id)
            .order_by(desc(DashboardCacheModel.refreshed_at))
            .offset(skip)
            .limit(limit)
        )
        result = await session.execute(stmt)
        models = result.unique().scalars().all()
        return [DashboardCacheMapper.to_domain(model) for model in models]

    async def list_stale(
        self, max_age_minutes: int = 60, skip: int = 0, limit: int = 100
    ) -> List[DashboardCache]:
        """List stale dashboard cache entries."""
        session = self.unit_of_work.session
        cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=max_age_minutes)

        stmt = (
            select(DashboardCacheModel)
            .options(joinedload(DashboardCacheModel.organization))
            .where(DashboardCacheModel.refreshed_at < cutoff_time)
            .order_by(desc(DashboardCacheModel.refreshed_at))
            .offset(skip)
            .limit(limit)
        )
        result = await session.execute(stmt)
        models = result.unique().scalars().all()
        return [DashboardCacheMapper.to_domain(model) for model in models]

    async def list_fresh(
        self,
        organization_id: Optional[int] = None,
        max_age_minutes: int = 60,
        skip: int = 0,
        limit: int = 100,
    ) -> List[DashboardCache]:
        """List fresh (non-stale) dashboard cache entries."""
        session = self.unit_of_work.session
        cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=max_age_minutes)

        stmt = (
            select(DashboardCacheModel)
            .options(joinedload(DashboardCacheModel.organization))
            .where(DashboardCacheModel.refreshed_at >= cutoff_time)
            .order_by(desc(DashboardCacheModel.refreshed_at))
            .offset(skip)
            .limit(limit)
        )

        if organization_id:
            stmt = stmt.where(DashboardCacheModel.organization_id == organization_id)

        result = await session.execute(stmt)
        models = result.unique().scalars().all()
        return [DashboardCacheMapper.to_domain(model) for model in models]

    # -------------------------------------------
    # Repository-specific methods
    # -------------------------------------------
    async def count_by_organization(self, organization_id: int) -> int:
        """Count dashboard cache entries for an organization."""
        session = self.unit_of_work.session
        stmt = select(func.count(DashboardCacheModel.id)).where(
            DashboardCacheModel.organization_id == organization_id
        )
        result = await session.scalar(stmt)
        return result or 0

    async def count_stale(self, max_age_minutes: int = 60) -> int:
        """Count stale dashboard cache entries."""
        session = self.unit_of_work.session
        cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=max_age_minutes)

        stmt = select(func.count(DashboardCacheModel.id)).where(
            DashboardCacheModel.refreshed_at < cutoff_time
        )
        result = await session.scalar(stmt)
        return result or 0

    async def get_cache_stats(
        self, organization_id: Optional[int] = None, max_age_minutes: int = 60
    ) -> Dict[str, Any]:
        """Get cache statistics including total entries, stale entries, etc."""
        session = self.unit_of_work.session
        cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=max_age_minutes)

        # Base conditions
        conditions = []
        if organization_id:
            conditions.append(DashboardCacheModel.organization_id == organization_id)

        # Total count
        total_stmt = select(func.count(DashboardCacheModel.id))
        if conditions:
            total_stmt = total_stmt.where(and_(*conditions))
        total_count = await session.scalar(total_stmt) or 0

        # Stale count
        stale_conditions = [DashboardCacheModel.refreshed_at < cutoff_time] + conditions
        stale_stmt = select(func.count(DashboardCacheModel.id)).where(
            and_(*stale_conditions)
        )
        stale_count = await session.scalar(stale_stmt) or 0

        # Fresh count
        fresh_conditions = [
            DashboardCacheModel.refreshed_at >= cutoff_time
        ] + conditions
        fresh_stmt = select(func.count(DashboardCacheModel.id)).where(
            and_(*fresh_conditions)
        )
        fresh_count = await session.scalar(fresh_stmt) or 0

        return {
            "total_entries": total_count,
            "fresh_entries": fresh_count,
            "stale_entries": stale_count,
            "fresh_percentage": (fresh_count / total_count * 100)
            if total_count > 0
            else 0,
            "organization_id": organization_id,
            "max_age_minutes": max_age_minutes,
            "cutoff_time": cutoff_time,
        }
