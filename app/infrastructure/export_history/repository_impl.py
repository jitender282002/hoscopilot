"""Export History Repository Implementation."""
from __future__ import annotations

from abc import ABC
from typing import Optional, List

from sqlalchemy import select

from app.domain.export_history.entities import ExportHistory
from app.domain.export_history.interfaces import ExportHistoryRepositoryInterface
from app.infrastructure.db.models.export_history import ExportHistoryModel
from app.infrastructure.db.unit_of_work import UnitOfWork


class ExportHistoryRepositoryImpl(ExportHistoryRepositoryInterface, ABC):
    """Export History repository implementation using Unit of Work."""

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work
        self.model = ExportHistoryModel

    async def create(self, export: ExportHistory) -> ExportHistory:
        """Create a new export history record."""
        session = self.unit_of_work.session
        model = ExportHistoryModel(
            user_id=export.user_id,
            export_type=export.export_type,
            status=export.status,
            file_path=export.file_path,
            file_size=export.file_size,
            created_at=export.created_at,
            completed_at=export.completed_at,
        )
        session.add(model)
        await session.flush()
        await session.refresh(model)
        return self._to_domain(model)

    async def get_by_id(self, export_id: str) -> Optional[ExportHistory]:
        """Get export history by ID."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(ExportHistoryModel).where(ExportHistoryModel.id == int(export_id))
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def find_by_user_id(self, user_id: str) -> List[ExportHistory]:
        """Find export history by user ID."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(ExportHistoryModel).where(ExportHistoryModel.user_id == user_id)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def find_by_status(self, status: str) -> List[ExportHistory]:
        """Find export history by status."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(ExportHistoryModel).where(ExportHistoryModel.status == status)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[ExportHistory]:
        """List all export history records with pagination."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(ExportHistoryModel).offset(skip).limit(limit)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def update(self, export: ExportHistory) -> ExportHistory:
        """Update an existing export history record."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(ExportHistoryModel).where(ExportHistoryModel.id == getattr(export, 'id', None))
        )
        model = result.scalar_one_or_none()
        if model:
            model.status = export.status
            model.file_path = export.file_path
            model.file_size = export.file_size
            model.completed_at = export.completed_at
            await session.flush()
            await session.refresh(model)
            return self._to_domain(model)
        return export

    async def delete(self, export_id: str) -> bool:
        """Delete an export history record."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(ExportHistoryModel).where(ExportHistoryModel.id == int(export_id))
        )
        model = result.scalar_one_or_none()
        if model:
            await session.delete(model)
            return True
        return False

    def _to_domain(self, model: ExportHistoryModel) -> ExportHistory:
        """Convert model to domain entity."""
        return ExportHistory(
            user_id=model.user_id,
            export_type=model.export_type,
            resource_type=model.resource_type,
            filename=model.filename,
            file_path=model.file_path,
            status=model.status,
            error_message=model.error_message,
        )


class ExportTaskRepositoryImpl:
    """Export Task repository implementation stub."""
    
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work
    
    async def create_task(self, task):
        raise NotImplementedError("ExportTaskRepositoryImpl is not fully implemented")
    
    async def get_task_by_id(self, task_id: str):
        raise NotImplementedError("ExportTaskRepositoryImpl is not fully implemented")
    
    async def update_task(self, task):
        raise NotImplementedError("ExportTaskRepositoryImpl is not fully implemented")
    
    async def get_pending_tasks(self):
        raise NotImplementedError("ExportTaskRepositoryImpl is not fully implemented")
    
    async def get_running_tasks(self):
        raise NotImplementedError("ExportTaskRepositoryImpl is not fully implemented")

