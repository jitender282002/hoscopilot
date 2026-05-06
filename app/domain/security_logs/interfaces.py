"""Security Logs Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.security_logs.entities import SecurityLog


class SecurityLogsRepositoryInterface(ABC):
    """Repository interface for security logs."""

    @abstractmethod
    async def create(self, log: SecurityLog) -> SecurityLog:
        """Create a new security log."""
        pass

    @abstractmethod
    async def get_by_id(self, log_id: str) -> Optional[SecurityLog]:
        """Get security log by ID."""
        pass

    @abstractmethod
    async def find_by_user_id(self, user_id: str) -> List[SecurityLog]:
        """Find security logs by user ID."""
        pass

    @abstractmethod
    async def find_by_event_type(self, event_type: str) -> List[SecurityLog]:
        """Find security logs by event type."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[SecurityLog]:
        """List all security logs with pagination."""
        pass

    @abstractmethod
    async def update(self, log: SecurityLog) -> SecurityLog:
        """Update an existing security log."""
        pass

    @abstractmethod
    async def delete(self, log_id: str) -> bool:
        """Delete a security log."""
        pass
