"""Export History Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.export_history.entities import ExportHistory, ExportTask


class ExportHistoryRepositoryInterface(ABC):
    """Repository interface for export history."""

    @abstractmethod
    async def create(self, export: ExportHistory) -> ExportHistory:
        """Create a new export history record."""
        pass

    @abstractmethod
    async def get_by_id(self, export_id: str) -> Optional[ExportHistory]:
        """Get export history by ID."""
        pass

    @abstractmethod
    async def find_by_user_id(self, user_id: str) -> List[ExportHistory]:
        """Find export history by user ID."""
        pass

    @abstractmethod
    async def find_by_status(self, status: str) -> List[ExportHistory]:
        """Find export history by status."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[ExportHistory]:
        """List all export history records with pagination."""
        pass

    @abstractmethod
    async def update(self, export: ExportHistory) -> ExportHistory:
        """Update an existing export history record."""
        pass

    @abstractmethod
    async def delete(self, export_id: str) -> bool:
        """Delete an export history record."""
        pass


class ExportTaskRepositoryInterface(ABC):
    """Repository interface for export tasks."""

    @abstractmethod
    async def create(self, task: "ExportTask") -> "ExportTask":
        """Create a new export task."""
        pass

    @abstractmethod
    async def get_by_id(self, task_id: str) -> Optional["ExportTask"]:
        """Get export task by ID."""
        pass

    @abstractmethod
    async def update(self, task: "ExportTask") -> "ExportTask":
        """Update an existing export task."""
        pass
