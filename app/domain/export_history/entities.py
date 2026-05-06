"""Export History Domain Entity."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.domain.shared.entities.base_entity import BaseEntity


class ExportHistory(BaseEntity):
    """Export History domain entity."""

    user_id: str
    export_type: str  # csv, pdf, excel
    resource_type: str
    filename: str
    file_path: Optional[str] = None
    status: str = "pending"  # pending, completed, failed
    created_at: datetime = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None

    def __init__(
        self,
        user_id: str,
        export_type: str,
        resource_type: str,
        filename: str,
        file_path: Optional[str] = None,
        status: str = "pending",
        error_message: Optional[str] = None,
    ):
        """Initialize ExportHistory entity."""
        self.user_id = user_id
        self.export_type = export_type
        self.resource_type = resource_type
        self.filename = filename
        self.file_path = file_path
        self.status = status
        self.error_message = error_message
        self.created_at = datetime.now(timezone.utc)


class ExportTask(BaseEntity):
    """Export Task domain entity."""

    task_id: str
    user_id: str
    export_type: str
    status: str = "pending"
    progress: int = 0
    created_at: datetime = None
    updated_at: Optional[datetime] = None

    def __init__(
        self,
        task_id: str,
        user_id: str,
        export_type: str,
        status: str = "pending",
        progress: int = 0,
    ):
        """Initialize ExportTask entity."""
        self.task_id = task_id
        self.user_id = user_id
        self.export_type = export_type
        self.status = status
        self.progress = progress
        self.created_at = datetime.now(timezone.utc)
        self.updated_at = None

