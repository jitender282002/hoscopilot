"""Custom Reports repository implementation."""

from __future__ import annotations

from abc import ABC
from typing import List, Optional

from sqlalchemy import select, and_

from app.domain.custom_reports.entities import CustomReport
from app.domain.custom_reports.interfaces import CustomReportRepositoryInterface
from app.infrastructure.db.models.custom_reports import CustomReportModel
from app.infrastructure.custom_reports.mapper import CustomReportMapper
from app.infrastructure.db.unit_of_work import UnitOfWork


class CustomReportRepositoryImpl(CustomReportRepositoryInterface, ABC):
    """Custom Reports repository implementation using SQLAlchemy with Unit of Work."""

    def __init__(self, unit_of_work: UnitOfWork):
        self._unit_of_work = unit_of_work
        self.model = CustomReportModel

    async def create(self, report: CustomReport) -> CustomReport:
        """Create a new custom report."""
        session = self._unit_of_work.session
        model = CustomReportMapper.to_model(report)
        session.add(model)
        await session.flush()
        await session.refresh(model)
        return CustomReportMapper.to_domain(model)

    async def get_by_id(self, report_id: int) -> Optional[CustomReport]:
        """Get custom report by ID."""
        session = self._unit_of_work.session
        result = await session.execute(
            select(self.model).where(self.model.id == report_id)
        )
        model = result.scalar_one_or_none()
        return CustomReportMapper.to_domain(model) if model else None

    async def find_by_organization(
        self, organization_id: Optional[int] = None, include_inactive: bool = False
    ) -> List[CustomReport]:
        """Find all custom reports for an organization.
        
        If organization_id is None, returns all reports (for admin).
        """
        session = self._unit_of_work.session
        conditions = []
        
        if organization_id is not None:
            conditions.append(self.model.organization_id == organization_id)
        
        if not include_inactive:
            conditions.append(self.model.is_active == True)
        
        if conditions:
            query = select(self.model).where(and_(*conditions)).order_by(self.model.created_at.desc())
        else:
            query = select(self.model).order_by(self.model.created_at.desc())
        
        result = await session.execute(query)
        models = result.scalars().all()
        return [CustomReportMapper.to_domain(model) for model in models]

    async def find_by_creator(
        self, user_id: int, include_inactive: bool = False
    ) -> List[CustomReport]:
        """Find all custom reports created by a user."""
        session = self._unit_of_work.session
        conditions = [self.model.created_by == user_id]
        if not include_inactive:
            conditions.append(self.model.is_active == True)
        
        result = await session.execute(
            select(self.model)
            .where(and_(*conditions))
            .order_by(self.model.created_at.desc())
        )
        models = result.scalars().all()
        return [CustomReportMapper.to_domain(model) for model in models]

    # Alias for backward compatibility
    async def find_by_user(
        self, user_id: int, include_inactive: bool = False
    ) -> List[CustomReport]:
        """Alias for find_by_creator."""
        return await self.find_by_creator(user_id, include_inactive)

    async def find_with_daily_email_enabled(self) -> List[CustomReport]:
        """Find all custom reports with send_email_daily=True (active only)."""
        session = self._unit_of_work.session
        send_daily = getattr(self.model, "send_email_daily", None)
        if send_daily is None:
            return []
        result = await session.execute(
            select(self.model)
            .where(self.model.is_active == True)
            .where(send_daily == True)
            .order_by(self.model.id)
        )
        models = result.scalars().all()
        return [CustomReportMapper.to_domain(m) for m in models]

    async def update(self, report: CustomReport) -> CustomReport:
        """Update an existing custom report."""
        session = self._unit_of_work.session
        result = await session.execute(
            select(self.model).where(self.model.id == report.id)
        )
        model = result.scalar_one_or_none()
        if model:
            CustomReportMapper.update_model(model, report)
            await session.flush()
            await session.refresh(model)
            return CustomReportMapper.to_domain(model)
        return report

    async def delete(self, report_id: int) -> bool:
        """Delete a custom report."""
        session = self._unit_of_work.session
        result = await session.execute(
            select(self.model).where(self.model.id == report_id)
        )
        model = result.scalar_one_or_none()
        if model:
            await session.delete(model)
            await session.flush()
            return True
        return False
