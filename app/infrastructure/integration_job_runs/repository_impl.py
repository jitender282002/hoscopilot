"""Integration Job Runs Repository Implementation."""
from __future__ import annotations

from abc import ABC
from typing import Optional, List

from sqlalchemy import select

from app.domain.integration_job_runs.entities import IntegrationJobRun
from app.domain.integration_job_runs.interfaces import IntegrationJobRunsRepositoryInterface
from app.infrastructure.db.models.ehr_integrations.job_run import IntegrationJobRunModel
from app.infrastructure.db.unit_of_work import UnitOfWork


class IntegrationJobRunsRepositoryImpl(IntegrationJobRunsRepositoryInterface, ABC):
    """Integration Job Runs repository implementation using Unit of Work."""

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work
        self.model = IntegrationJobRunModel

    async def create(self, job_run: IntegrationJobRun) -> IntegrationJobRun:
        """Create a new integration job run."""
        session = self.unit_of_work.session
        model = IntegrationJobRunModel(
            job_id=job_run.job_id,
            status=job_run.status,
            started_at=job_run.started_at,
            completed_at=job_run.completed_at,
            error_message=job_run.error_message,
        )
        session.add(model)
        await session.flush()
        await session.refresh(model)
        return self._to_domain(model)

    async def get_by_id(self, job_run_id: str) -> Optional[IntegrationJobRun]:
        """Get integration job run by ID."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(IntegrationJobRunModel).where(IntegrationJobRunModel.id == int(job_run_id))
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def find_by_job_id(self, job_id: str) -> List[IntegrationJobRun]:
        """Find job runs by job ID."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(IntegrationJobRunModel).where(IntegrationJobRunModel.job_id == job_id)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def find_by_status(self, status: str) -> List[IntegrationJobRun]:
        """Find job runs by status."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(IntegrationJobRunModel).where(IntegrationJobRunModel.status == status)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[IntegrationJobRun]:
        """List all integration job runs with pagination."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(IntegrationJobRunModel).offset(skip).limit(limit)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def update(self, job_run: IntegrationJobRun) -> IntegrationJobRun:
        """Update an existing integration job run."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(IntegrationJobRunModel).where(IntegrationJobRunModel.id == getattr(job_run, 'id', None))
        )
        model = result.scalar_one_or_none()
        if model:
            model.status = job_run.status
            model.completed_at = job_run.completed_at
            model.error_message = job_run.error_message
            await session.flush()
            await session.refresh(model)
            return self._to_domain(model)
        return job_run

    async def delete(self, job_run_id: str) -> bool:
        """Delete an integration job run."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(IntegrationJobRunModel).where(IntegrationJobRunModel.id == int(job_run_id))
        )
        model = result.scalar_one_or_none()
        if model:
            await session.delete(model)
            return True
        return False

    def _to_domain(self, model: IntegrationJobRunModel) -> IntegrationJobRun:
        """Convert model to domain entity."""
        return IntegrationJobRun(
            job_id=model.job_id,
            status=model.status,
            started_at=model.started_at,
            completed_at=model.completed_at,
            result=model.result,
            error=model.error,
        )
