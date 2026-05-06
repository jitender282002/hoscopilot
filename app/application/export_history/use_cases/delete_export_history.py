"""Delete Export History Use Case."""
from datetime import datetime
from typing import Any

from app.application.export_history.dto.request import DeleteExportHistoryDTO
from app.application.export_history.dto.response import DeleteExportHistoryResponseDTO
from app.domain.export_history.interfaces import ExportHistoryRepositoryInterface


class DeleteExportHistoryUseCase:
    """Use case for deleting export history."""

    def __init__(
        self, export_history_repo: ExportHistoryRepositoryInterface, audit_logger: Any, unit_of_work: Any = None
    ):
        self._repository = export_history_repo
        self.audit_logger = audit_logger
        self.unit_of_work = unit_of_work

    async def execute(
        self, dto: DeleteExportHistoryDTO
    ) -> DeleteExportHistoryResponseDTO:
        # Check confirm
        if not dto.confirm:
            raise ValueError(
                "Deletion must be confirmed"
            )  # DTO validates this too, but double check

        success = await self._repository.delete(str(dto.export_id))
        
        if success and self.unit_of_work:
            from app.domain.export_history.events import event_export_deleted
            event = event_export_deleted(str(dto.export_id), actor_id=None)
            self.unit_of_work.collect([event])
            await self.unit_of_work.commit()

        return DeleteExportHistoryResponseDTO(
            id=dto.export_id,
            status="deleted" if success else "failed",
            message="Export deleted successfully"
            if success
            else "Failed to delete export or not found",
            deleted_at=datetime.now(timezone.utc),
        )
