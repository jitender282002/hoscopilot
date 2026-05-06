"""AI Agent Logs Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.ai_agent_logs.entities import AIAgentLog


class AIAgentLogsRepositoryInterface(ABC):
    """Repository interface for AI agent logs."""

    @abstractmethod
    async def create(self, log: AIAgentLog) -> AIAgentLog:
        """Create a new AI agent log."""
        pass

    @abstractmethod
    async def get_by_id(self, log_id: str) -> Optional[AIAgentLog]:
        """Get AI agent log by ID."""
        pass

    @abstractmethod
    async def find_by_agent_id(self, agent_id: str) -> List[AIAgentLog]:
        """Find AI agent logs by agent ID."""
        pass

    @abstractmethod
    async def find_by_status(self, status: str) -> List[AIAgentLog]:
        """Find AI agent logs by status."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[AIAgentLog]:
        """List all AI agent logs with pagination."""
        pass

    @abstractmethod
    async def update(self, log: AIAgentLog) -> AIAgentLog:
        """Update an existing AI agent log."""
        pass

    @abstractmethod
    async def delete(self, log_id: str) -> bool:
        """Delete an AI agent log."""
        pass
