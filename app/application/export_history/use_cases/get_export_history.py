"""Get Export History Use Case."""
from __future__ import annotations

from typing import Optional

from app.application.export_history.dto.request import GetExportHistoryDTO
from app.application.export_history.dto.response import ExportHistoryResponseDTO
from app.domain.export_history.interfaces import ExportHistoryRepositoryInterface


class GetExportHistoryUseCase:
    """Use case for getting export history."""

    def __init__(self, export_history_repo: ExportHistoryRepositoryInterface):
        self._repository = export_history_repo

    async def execute(
        self, dto: GetExportHistoryDTO
    ) -> Optional[ExportHistoryResponseDTO]:
        export = await self._repository.get_by_id(str(dto.export_id))
        if not export:
            return None

        return ExportHistoryResponseDTO(
            id=int(export.id) if export.id else dto.export_id,
            export_name=export.filename.rsplit(".", 1)[0]
            if export.filename
            else "Export",
            export_type=export.export_type,
            status=export.status,
            organization_id=0,  # Entity does not store org_id
            user_id=int(export.user_id) if export.user_id.isdigit() else 0,
            data_source=export.resource_type,
            file_path=export.file_path,
            error_message=export.error_message,
            created_at=export.created_at,
            updated_at=export.updated_at or export.created_at,
            completed_at=export.completed_at,
            retry_count=0,
            max_retries=3,
        )
