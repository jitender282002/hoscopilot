"""Cleanup Old Exports Use Case."""
from typing import Any

from app.domain.export_history.interfaces import ExportHistoryRepositoryInterface


class CleanupOldExportsUseCase:
    """Use case for cleaning up old exports."""

    def __init__(
        self, export_history_repo: ExportHistoryRepositoryInterface, settings: Any
    ):
        self._repository = export_history_repo
        self.settings = settings

    async def execute(self, days_old: int = 30) -> int:
        """Delete exports older than N days."""
        # Future implementation should use repository specific bulk delete method.
        # Current repository interface does not support bulk deletion by date.
        return 0
