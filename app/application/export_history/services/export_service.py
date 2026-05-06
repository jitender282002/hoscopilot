"""Export Service."""
from typing import Any


class ExportService:
    """Service for handling export operations."""

    def __init__(
        self,
        create_export_history: Any,
        get_export_history: Any,
        update_export_history: Any,
        delete_export_history: Any,
        list_exports: Any,
        create_export_task: Any,
        process_export_task: Any,
        cleanup_old_exports: Any,
    ):
        self.create_export_history_use_case = create_export_history
        self.get_export_history_use_case = get_export_history
        self.update_export_history_use_case = update_export_history
        self.delete_export_history_use_case = delete_export_history
        self.list_exports_use_case = list_exports
        self.create_export_task_use_case = create_export_task
        self.process_export_task_use_case = process_export_task
        self.cleanup_old_exports_use_case = cleanup_old_exports

    async def create_export_history(self, *args: Any, **kwargs: Any) -> Any:
        return await self.create_export_history_use_case.execute(*args, **kwargs)

    async def get_export_history(self, *args: Any, **kwargs: Any) -> Any:
        return await self.get_export_history_use_case.execute(*args, **kwargs)

    async def update_export_history(self, *args: Any, **kwargs: Any) -> Any:
        return await self.update_export_history_use_case.execute(*args, **kwargs)

    async def delete_export_history(self, *args: Any, **kwargs: Any) -> Any:
        return await self.delete_export_history_use_case.execute(*args, **kwargs)

    async def list_exports(self, *args: Any, **kwargs: Any) -> Any:
        return await self.list_exports_use_case.execute(*args, **kwargs)

    async def create_export_task(self, *args: Any, **kwargs: Any) -> Any:
        return await self.create_export_task_use_case.execute(*args, **kwargs)

    async def process_export_task(self, *args: Any, **kwargs: Any) -> Any:
        return await self.process_export_task_use_case.execute(*args, **kwargs)

    async def cleanup_old_exports(self, *args: Any, **kwargs: Any) -> Any:
        return await self.cleanup_old_exports_use_case.execute(*args, **kwargs)
