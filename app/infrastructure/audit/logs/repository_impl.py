"""Audit Logs Repository Implementation."""
from __future__ import annotations

from typing import Optional, List

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.audit.logs.entities import AuditLog
from app.domain.audit.logs.interfaces import AuditLogsRepositoryInterface
from app.infrastructure.db.models.audit.log import AuditLogModel


class AuditLogsRepositoryImpl(AuditLogsRepositoryInterface):
    """Audit Logs repository implementation using SQLAlchemy.
    
    Uses session_factory directly to allow independent transaction management,
    similar to SecurityLogsRepositoryImpl. This ensures audit logs are persisted
    immediately and independently of other transactions.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]):
        self.session_factory = session_factory
        self.model = AuditLogModel

    async def create(self, log: AuditLog) -> AuditLog:
        """Create a new audit log entry."""
        async with self.session_factory() as session:
            # Map generic details/metadata to model fields if model specific fields are empty
            new_data = log.new_data
            if not new_data and log.details:
                new_data = log.details
                
            old_data = log.old_data
            if not old_data and log.metadata:
                old_data = log.metadata
                
            model = AuditLogModel(
                action=log.action,
                target_type=log.target_type,
                target_id=log.target_id,
                actor_admin_id=log.actor_admin_id,
                actor_org_user_id=log.actor_org_user_id,
                organization_id=log.organization_id,
                severity=log.severity,
                ip_address=log.ip_address,
                user_agent=log.user_agent,
                request_id=log.request_id,
                old_data=old_data,
                new_data=new_data,
                created_at=log.created_at,
            )
            session.add(model)
            # Flush to get the generated ID, then refresh within the same transaction
            await session.flush()
            await session.refresh(model)
            # Now commit everything
            await session.commit()
            return self._to_domain(model)

    async def get_by_id(self, log_id: str) -> Optional[AuditLog]:
        """Get audit log by ID."""
        async with self.session_factory() as session:
            result = await session.execute(
                select(AuditLogModel).where(AuditLogModel.id == log_id)
            )
            model = result.scalar_one_or_none()
            return self._to_domain(model) if model else None

    async def find_by_user_id(self, user_id: str) -> List[AuditLog]:
        """Find audit logs by user ID (checking both admin and org user)."""
        async with self.session_factory() as session:
            try:
                user_id_int = int(user_id)
            except ValueError:
                return []
                
            stmt = select(AuditLogModel).where(
                (AuditLogModel.actor_admin_id == user_id_int) | 
                (AuditLogModel.actor_org_user_id == user_id_int)
            ).order_by(desc(AuditLogModel.created_at))
            result = await session.execute(stmt)
            models = result.scalars().all()
            return [self._to_domain(model) for model in models]

    async def find_by_action(self, action: str) -> List[AuditLog]:
        """Find audit logs by action type."""
        async with self.session_factory() as session:
            result = await session.execute(
                select(AuditLogModel)
                .where(AuditLogModel.action == action)
                .order_by(desc(AuditLogModel.created_at))
            )
            models = result.scalars().all()
            return [self._to_domain(model) for model in models]

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[AuditLog]:
        """List all audit logs with pagination."""
        async with self.session_factory() as session:
            result = await session.execute(
                select(AuditLogModel)
                .order_by(desc(AuditLogModel.created_at))
                .offset(skip)
                .limit(limit)
            )
            models = result.scalars().all()
            return [self._to_domain(model) for model in models]

    async def update(self, log: AuditLog) -> AuditLog:
        """Update an existing audit log."""
        # Audit logs are generally immutable, but implementing for interface compliance
        async with self.session_factory() as session:
            if not log.id:
                return log

            result = await session.execute(
                select(AuditLogModel).where(AuditLogModel.id == str(log.id))
            )
            model = result.scalar_one_or_none()
            
            if model:
                model.action = log.action
                model.target_type = log.target_type
                model.target_id = log.target_id
                await session.commit()
                await session.refresh(model)
                return self._to_domain(model)
            return log

    async def delete(self, log_id: str) -> bool:
        """Delete an audit log."""
        async with self.session_factory() as session:
            result = await session.execute(
                select(AuditLogModel).where(AuditLogModel.id == log_id)
            )
            model = result.scalar_one_or_none()
            if model:
                await session.delete(model)
                await session.commit()
                return True
            return False

    def _to_domain(self, model: AuditLogModel) -> AuditLog:
        """Convert model to domain entity."""
        # Use details/metadata for new_data/old_data if we merged them
        details = model.new_data
        metadata = model.old_data
        
        return AuditLog(
            id=str(model.id),
            action=model.action,
            target_type=model.target_type,
            target_id=model.target_id,
            actor_admin_id=model.actor_admin_id,
            actor_org_user_id=model.actor_org_user_id,
            organization_id=model.organization_id,
            severity=model.severity,
            ip_address=model.ip_address,
            user_agent=model.user_agent,
            request_id=model.request_id,
            old_data=model.old_data,
            new_data=model.new_data,
            details=details,
            metadata=metadata,
            created_at=model.created_at,
        )
