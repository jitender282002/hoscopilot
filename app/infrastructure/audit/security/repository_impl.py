"""Audit Security Repository Implementation."""
from __future__ import annotations

from abc import ABC
from typing import Optional, List

from sqlalchemy import select

from app.domain.audit.security.entities import AuditSecurityEvent
from app.domain.audit.security.interfaces import AuditSecurityRepositoryInterface
from app.infrastructure.db.models.audit.security_event import AuditSecurityEventModel
from app.infrastructure.db.unit_of_work import UnitOfWork


class AuditSecurityRepositoryImpl(AuditSecurityRepositoryInterface, ABC):
    """Audit Security repository implementation using SQLAlchemy with Unit of Work."""

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work
        self.model = AuditSecurityEventModel

    async def create(self, event: AuditSecurityEvent) -> AuditSecurityEvent:
        """Create a new security audit event."""
        session = self.unit_of_work.session
        model = AuditSecurityEventModel(
            event_type=event.event_type,
            severity=event.severity,
            description=event.description,
            affected_user_id=event.affected_user_id,
            triggered_by_user_id=event.triggered_by_user_id,
            resource=event.resource,
            details=event.details,
        )
        session.add(model)
        await session.flush()
        await session.refresh(model)
        return self._to_domain(model)

    async def get_by_id(self, event_id: str) -> Optional[AuditSecurityEvent]:
        """Get security audit event by ID."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AuditSecurityEventModel).where(AuditSecurityEventModel.id == event_id)
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def find_by_event_type(self, event_type: str) -> List[AuditSecurityEvent]:
        """Find security audit events by event type."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AuditSecurityEventModel).where(AuditSecurityEventModel.event_type == event_type)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def find_by_severity(self, severity: str) -> List[AuditSecurityEvent]:
        """Find security audit events by severity level."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AuditSecurityEventModel).where(AuditSecurityEventModel.severity == severity)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[AuditSecurityEvent]:
        """List all security audit events with pagination."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AuditSecurityEventModel).offset(skip).limit(limit)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def update(self, event: AuditSecurityEvent) -> AuditSecurityEvent:
        """Update an existing security audit event."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AuditSecurityEventModel).where(AuditSecurityEventModel.id == getattr(event, 'id', None))
        )
        model = result.scalar_one_or_none()
        if model:
            model.event_type = event.event_type
            model.severity = event.severity
            model.description = event.description
            model.affected_user_id = event.affected_user_id
            model.triggered_by_user_id = event.triggered_by_user_id
            model.resource = event.resource
            model.details = event.details
            await session.flush()
            await session.refresh(model)
            return self._to_domain(model)
        return event

    async def delete(self, event_id: str) -> bool:
        """Delete a security audit event."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AuditSecurityEventModel).where(AuditSecurityEventModel.id == event_id)
        )
        model = result.scalar_one_or_none()
        if model:
            await session.delete(model)
            return True
        return False

    def _to_domain(self, model: AuditSecurityEventModel) -> AuditSecurityEvent:
        """Convert model to domain entity."""
        return AuditSecurityEvent(
            event_type=model.event_type,
            severity=model.severity,
            description=model.description,
            affected_user_id=model.affected_user_id,
            triggered_by_user_id=model.triggered_by_user_id,
            resource=model.resource,
            details=model.details,
        )
