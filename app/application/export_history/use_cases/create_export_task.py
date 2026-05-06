"""Create Export Task Use Case."""
from typing import Any

from app.domain.export_history.entities import ExportTask


class CreateExportTaskUseCase:
    """Use case for creating export tasks."""

    def __init__(
        self, export_task_repo: Any, export_history_repo: Any, audit_logger: Any, unit_of_work: Any = None
    ):
        self.export_task_repo = export_task_repo
        self.export_history_repo = export_history_repo
        self.audit_logger = audit_logger
        self.unit_of_work = unit_of_work

    async def execute(self, task_id: str, user_id: str, export_type: str) -> ExportTask:
        task = ExportTask(task_id=task_id, user_id=user_id, export_type=export_type)
        
        async with self.unit_of_work:
            if self.export_task_repo and hasattr(self.export_task_repo, "create"):
                await self.export_task_repo.create(task)
            
            # Create domain event (Task Creation)
            from app.domain.export_history.events import event_task_created
            event = event_task_created(
                task,
                actor_id=int(user_id) if user_id and user_id.isdigit() else None
            )
            self.unit_of_work.collect([event])
            
            await self.unit_of_work.commit()

        return task
