"""Update Export History Use Case."""
from typing import Any

from app.domain.export_history.interfaces import ExportHistoryRepositoryInterface


class UpdateExportHistoryUseCase:
    """Use case for updating export history."""

    def __init__(
        self, export_history_repo: ExportHistoryRepositoryInterface, audit_logger: Any, unit_of_work: Any = None
    ):
        self._repository = export_history_repo
        self.audit_logger = audit_logger
        self.unit_of_work = unit_of_work

    async def execute(
        self, export_id: int, status: str = None, error_message: str = None
    ) -> Any:
        # Fetch
        export = await self._repository.get_by_id(str(export_id))
        if not export:
            raise Exception("Export not found")

        if status:
            export.status = status
        if error_message:
            export.error_message = error_message

        # Update
        updated = await self._repository.update(export)

        if self.unit_of_work:
            from app.domain.export_history.events import event_export_updated
            event = event_export_updated(updated, actor_id=None) # TODO: actor_id
            self.unit_of_work.collect([event])
            await self.unit_of_work.commit()

        return updated
