from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any, Tuple

from app.domain.audit_logs.entities import AuditLog


class AuditLogReader(ABC):
    """Interface for reading audit log data."""

    @abstractmethod
    async def get_by_id(self, log_id: int) -> Optional[AuditLog]:
        """Get audit log by ID."""
        ...

    @abstractmethod
    async def list_by_actor_admin(
        self, admin_id: int, skip: int = 0, limit: int = 100
    ) -> List[AuditLog]:
        """List audit logs by admin actor."""
        ...

    @abstractmethod
    async def list_by_actor_org_user(
        self, org_user_id: int, skip: int = 0, limit: int = 100
    ) -> List[AuditLog]:
        """List audit logs by org user actor."""
        ...

    @abstractmethod
    async def list_by_organization(
        self, organization_id: int, skip: int = 0, limit: int = 100
    ) -> List[AuditLog]:
        """List audit logs by organization."""
        ...

    @abstractmethod
    async def list_by_target(
        self, target_type: str, target_id: str, skip: int = 0, limit: int = 100
    ) -> List[AuditLog]:
        """List audit logs by target."""
        ...

    @abstractmethod
    async def list_by_action(
        self, action: str, skip: int = 0, limit: int = 100
    ) -> List[AuditLog]:
        """List audit logs by action."""
        ...

    @abstractmethod
    async def list_by_severity(
        self, severity: str, skip: int = 0, limit: int = 100
    ) -> List[AuditLog]:
        """List audit logs by severity."""
        ...

    @abstractmethod
    async def list_with_filters(
        self,
        filters: Dict[str, Any],
        skip: int = 0,
        limit: int = 100,
    ) -> Tuple[List[AuditLog], int]:
        """List audit logs with filters and return total count."""
        ...


class AuditLogWriter(ABC):
    """Interface for writing audit log data."""

    @abstractmethod
    async def create(self, audit_log: AuditLog) -> AuditLog:
        """Create a new audit log entry."""
        ...


class AuditLogCounter(ABC):
    """Interface for counting audit log data."""

    @abstractmethod
    async def count_by_actor_admin(self, admin_id: int) -> int:
        """Count audit logs by admin actor."""
        ...

    @abstractmethod
    async def count_by_actor_org_user(self, org_user_id: int) -> int:
        """Count audit logs by org user actor."""
        ...

    @abstractmethod
    async def count_by_organization(self, organization_id: int) -> int:
        """Count audit logs by organization."""
        ...


class AuditLogRepository(AuditLogReader, AuditLogWriter, AuditLogCounter):
    """Combined audit log repository interface."""
    pass
