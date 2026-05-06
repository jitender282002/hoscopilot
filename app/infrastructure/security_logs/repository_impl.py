from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select, desc, and_, update, delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.security_logs.entities import SecurityLog
from app.domain.security_logs.interfaces import SecurityLogsRepositoryInterface
from app.infrastructure.db.models.audit.security_log import SecurityLogModel


class SecurityLogsRepositoryImpl(SecurityLogsRepositoryInterface):
    """SQLAlchemy implementation of SecurityLogsRepository.
    
    Uses session_factory directly to allow independent transaction management.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]):
        self.session_factory = session_factory

    async def create(self, log: SecurityLog) -> SecurityLog:
        """Create a new security log entry."""
        async with self.session_factory() as session:
            # Determine user_id to store
            user_id_val = "system"
            if log.org_user_id:
                user_id_val = str(log.org_user_id)
            elif log.admin_id:
                user_id_val = str(log.admin_id)

            model = SecurityLogModel(
                user_id=user_id_val,
                event_type=log.event_type,
                description=log.description,
                ip_address=log.ip_address,
                user_agent=log.user_agent,
                resource=log.resource,
                action=log.action,
                status=log.status,
                severity=log.severity,
                event_metadata=log.event_metadata,
            )
            session.add(model)
            await session.commit()
            await session.refresh(model)
            return self._to_domain(model)

    async def get_by_id(self, log_id: str) -> Optional[SecurityLog]:
        """Get security log by ID."""
        async with self.session_factory() as session:
            result = await session.execute(
                select(SecurityLogModel).where(SecurityLogModel.id == log_id)
            )
            model = result.unique().scalar_one_or_none()
            return self._to_domain(model) if model else None

    async def find_by_user_id(self, user_id: str) -> List[SecurityLog]:
        """Find security logs by user ID."""
        async with self.session_factory() as session:
            stmt = (
                select(SecurityLogModel)
                .where(SecurityLogModel.user_id == user_id)
                .order_by(desc(SecurityLogModel.created_at))
            )
            result = await session.execute(stmt)
            return [self._to_domain(row) for row in result.scalars().all()]

    async def find_by_event_type(self, event_type: str) -> List[SecurityLog]:
        """Find security logs by event type."""
        async with self.session_factory() as session:
            stmt = (
                select(SecurityLogModel)
                .where(SecurityLogModel.event_type == event_type)
                .order_by(desc(SecurityLogModel.created_at))
            )
            result = await session.execute(stmt)
            return [self._to_domain(row) for row in result.scalars().all()]

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[SecurityLog]:
        """List all security logs with pagination."""
        async with self.session_factory() as session:
            stmt = (
                select(SecurityLogModel)
                .order_by(desc(SecurityLogModel.created_at))
                .limit(limit)
                .offset(skip)
            )
            result = await session.execute(stmt)
            return [self._to_domain(row) for row in result.scalars().all()]

    async def update(self, log: SecurityLog) -> SecurityLog:
        """Update an existing security log."""
        # Typically security logs are immutable, but implementing for interface compliance
        async with self.session_factory() as session:
            stmt = select(SecurityLogModel).where(SecurityLogModel.id == log.id)
            model = await session.scalar(stmt)
            
            if not model:
                return log
            
            # Update mutable fields if any...
            model.description = log.description
            model.status = log.status
            model.severity = log.severity
            
            await session.commit()
            await session.refresh(model)
            return self._to_domain(model)

    async def delete(self, log_id: str) -> bool:
        """Delete a security log."""
        async with self.session_factory() as session:
            stmt = delete(SecurityLogModel).where(SecurityLogModel.id == log_id)
            result = await session.execute(stmt)
            await session.commit()
            return result.rowcount > 0

    # Additional utility methods
    async def get_by_ip_address(
        self, ip_address: str, limit: int = 100, offset: int = 0
    ) -> List[SecurityLog]:
        """Get security logs for a specific IP address."""
        async with self.session_factory() as session:
            stmt = (
                select(SecurityLogModel)
                .where(SecurityLogModel.ip_address == ip_address)
                .order_by(desc(SecurityLogModel.created_at))
                .limit(limit)
                .offset(offset)
            )
            result = await session.execute(stmt)
            return [self._to_domain(row) for row in result.scalars().all()]

    async def get_recent_failures(
        self, ip_address: str, event_type: str, minutes: int = 30
    ) -> int:
        """Get count of recent failed attempts for an IP and event type."""
        async with self.session_factory() as session:
            from datetime import datetime, timedelta, timezone
            cutoff = datetime.now(timezone.utc) - timedelta(minutes=minutes)
            
            stmt = select(SecurityLogModel).where(
                and_(
                    SecurityLogModel.ip_address == ip_address,
                    SecurityLogModel.event_type == event_type,
                    SecurityLogModel.status == "failure", # Assuming failure status string
                    SecurityLogModel.created_at >= cutoff
                )
            )
            
            result = await session.execute(stmt)
            return len(result.scalars().all())

    def _to_domain(self, model: SecurityLogModel) -> SecurityLog:
        org_user_id = None
        if model.user_id and model.user_id.isdigit():
             org_user_id = int(model.user_id)

        return SecurityLog(
            id=str(model.id),
            org_user_id=org_user_id, # ambiguous mapping
            event_type=model.event_type,
            description=model.description,
            ip_address=model.ip_address,
            user_agent=model.user_agent,
            resource=model.resource,
            action=model.action,
            status=model.status,
            severity=model.severity,
            event_metadata=model.event_metadata,
            created_at=model.created_at,
            updated_at=model.updated_at
        )
