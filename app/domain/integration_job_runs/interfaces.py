"""Integration Job Runs Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.integration_job_runs.entities import IntegrationJobRun


class IntegrationJobRunsRepositoryInterface(ABC):
    """Repository interface for integration job runs."""

    @abstractmethod
    async def create(self, job_run: IntegrationJobRun) -> IntegrationJobRun:
        """Create a new integration job run."""
        pass

    @abstractmethod
    async def get_by_id(self, job_run_id: str) -> Optional[IntegrationJobRun]:
        """Get integration job run by ID."""
        pass

    @abstractmethod
    async def find_by_job_id(self, job_id: str) -> List[IntegrationJobRun]:
        """Find job runs by job ID."""
        pass

    @abstractmethod
    async def find_by_status(self, status: str) -> List[IntegrationJobRun]:
        """Find job runs by status."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[IntegrationJobRun]:
        """List all integration job runs with pagination."""
        pass

    @abstractmethod
    async def update(self, job_run: IntegrationJobRun) -> IntegrationJobRun:
        """Update an existing integration job run."""
        pass

    @abstractmethod
    async def delete(self, job_run_id: str) -> bool:
        """Delete an integration job run."""
        pass
