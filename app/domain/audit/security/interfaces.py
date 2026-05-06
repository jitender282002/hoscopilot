"""Audit Security Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.audit.security.entities import AuditSecurityEvent


class AuditSecurityRepositoryInterface(ABC):
    """Repository interface for audit security events."""

    @abstractmethod
    async def create(self, event: AuditSecurityEvent) -> AuditSecurityEvent:
        """Create a new security audit event."""
        pass

    @abstractmethod
    async def get_by_id(self, event_id: str) -> Optional[AuditSecurityEvent]:
        """Get security audit event by ID."""
        pass

    @abstractmethod
    async def find_by_event_type(self, event_type: str) -> List[AuditSecurityEvent]:
        """Find security audit events by event type."""
        pass

    @abstractmethod
    async def find_by_severity(self, severity: str) -> List[AuditSecurityEvent]:
        """Find security audit events by severity level."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[AuditSecurityEvent]:
        """List all security audit events with pagination."""
        pass

    @abstractmethod
    async def update(self, event: AuditSecurityEvent) -> AuditSecurityEvent:
        """Update an existing security audit event."""
        pass

    @abstractmethod
    async def delete(self, event_id: str) -> bool:
        """Delete a security audit event."""
        pass
