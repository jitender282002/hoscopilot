"""Audit Logs Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.audit.logs.entities import AuditLog


class AuditLogsRepositoryInterface(ABC):
    """Repository interface for audit logs."""

    @abstractmethod
    async def create(self, log: AuditLog) -> AuditLog:
        """Create a new audit log."""
        pass

    @abstractmethod
    async def get_by_id(self, log_id: str) -> Optional[AuditLog]:
        """Get audit log by ID."""
        pass

    @abstractmethod
    async def find_by_user_id(self, user_id: str) -> List[AuditLog]:
        """Find audit logs by user ID."""
        pass

    @abstractmethod
    async def find_by_action(self, action: str) -> List[AuditLog]:
        """Find audit logs by action type."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[AuditLog]:
        """List all audit logs with pagination."""
        pass

    @abstractmethod
    async def update(self, log: AuditLog) -> AuditLog:
        """Update an existing audit log."""
        pass

    @abstractmethod
    async def delete(self, log_id: str) -> bool:
        """Delete an audit log."""
        pass
