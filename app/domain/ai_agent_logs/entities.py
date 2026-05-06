"""AI Agent Logs Domain Entity."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.domain.shared.entities.base_entity import BaseEntity


class AIAgentLog(BaseEntity):
    """AI Agent Log domain entity."""

    agent_id: str
    agent_name: str
    status: str  # running, completed, failed, paused
    action_type: str
    description: Optional[str] = None
    result: Optional[dict] = None
    error: Optional[str] = None
    duration_seconds: Optional[float] = None
    created_at: datetime = None
    completed_at: Optional[datetime] = None

    def __init__(
        self,
        agent_id: str,
        agent_name: str,
        status: str,
        action_type: str,
        description: Optional[str] = None,
        result: Optional[dict] = None,
        error: Optional[str] = None,
        duration_seconds: Optional[float] = None,
    ):
        """Initialize AIAgentLog entity."""
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.status = status
        self.action_type = action_type
        self.description = description
        self.result = result
        self.error = error
        self.duration_seconds = duration_seconds
        self.created_at = datetime.now(timezone.utc)
