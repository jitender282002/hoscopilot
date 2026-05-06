"""Integration Job Runs Domain Entity."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.domain.shared.entities.base_entity import BaseEntity


class IntegrationJobRun(BaseEntity):
    """Integration Job Run domain entity."""

    job_id: str
    status: str  # pending, running, completed, failed
    started_at: datetime
    completed_at: Optional[datetime] = None
    result: Optional[dict] = None
    error: Optional[str] = None

    def __init__(
        self,
        job_id: str,
        status: str,
        started_at: datetime,
        completed_at: Optional[datetime] = None,
        result: Optional[dict] = None,
        error: Optional[str] = None,
    ):
        """Initialize IntegrationJobRun entity."""
        self.job_id = job_id
        self.status = status
        self.started_at = started_at
        self.completed_at = completed_at
        self.result = result
        self.error = error
