"""List Exports Use Case."""
from __future__ import annotations

from app.application.export_history.dto.request import ListExportHistoryDTO
from app.application.export_history.dto.response import (
    ExportHistoryListResponseDTO,
    PaginationMetadataDTO,
    ExportHistoryResponseDTO,
)
from app.domain.export_history.interfaces import ExportHistoryRepositoryInterface


class ListExportsUseCase:
    """Use case for listing exports."""

    def __init__(self, export_history_repo: ExportHistoryRepositoryInterface):
        self._repository = export_history_repo

    async def execute(
        self, dto: ListExportHistoryDTO
    ) -> ExportHistoryListResponseDTO[ExportHistoryResponseDTO]:
        skip = (dto.page - 1) * dto.limit

        # Route based on filters (Limit of current interface)
        if dto.user_id:
            items = await self._repository.find_by_user_id(str(dto.user_id))
            # Simplified: slice manually since repo method doesn't paginate
            items = items[skip : skip + dto.limit]
        elif dto.status:
            items = await self._repository.find_by_status(dto.status.value)
            items = items[skip : skip + dto.limit]
        else:
            items = await self._repository.list_all(skip=skip, limit=dto.limit)

        dtos = [
            ExportHistoryResponseDTO(
                id=int(item.id) if item.id else 0,
                export_name=item.filename.rsplit(".", 1)[0]
                if item.filename
                else "Export",
                export_type=item.export_type or "csv",
                status=item.status,
                organization_id=0,
                user_id=int(item.user_id) if item.user_id.isdigit() else 0,
                data_source=item.resource_type or "unknown",
                created_at=item.created_at,
                updated_at=item.updated_at or item.created_at,
                retry_count=0,
                max_retries=3,
            )
            for item in items
        ]

        total = 100  # Placeholder as interface doesn't return count

        return ExportHistoryListResponseDTO(
            items=dtos,
            pagination=PaginationMetadataDTO(
                total=total,
                page=dto.page,
                limit=dto.limit,
                total_pages=(total // dto.limit) + 1,
            ),
        )
