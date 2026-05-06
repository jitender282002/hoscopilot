"""AI Agent Logs Repository Implementation."""
from __future__ import annotations

from abc import ABC
from typing import Optional, List

from sqlalchemy import select

from app.domain.ai_agent_logs.entities import AIAgentLog
from app.domain.ai_agent_logs.interfaces import AIAgentLogsRepositoryInterface
from app.infrastructure.db.models.ai_agent_log import AIAgentLogModel
from app.infrastructure.db.unit_of_work import UnitOfWork


class AIAgentLogsRepositoryImpl(AIAgentLogsRepositoryInterface, ABC):
    """AI Agent Logs repository implementation using SQLAlchemy with Unit of Work."""

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work
        self.model = AIAgentLogModel

    async def create(self, log: AIAgentLog) -> AIAgentLog:
        """Create a new AI agent log."""
        session = self.unit_of_work.session
        model = AIAgentLogModel(
            agent_id=log.agent_id,
            agent_name=log.agent_name,
            status=log.status,
            action_type=log.action_type,
            description=log.description,
            result=log.result,
            error=log.error,
            duration_seconds=log.duration_seconds,
        )
        session.add(model)
        await session.flush()
        await session.refresh(model)
        return self._to_domain(model)

    async def get_by_id(self, log_id: int) -> Optional[AIAgentLog]:
        """Get AI agent log by ID."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AIAgentLogModel).where(AIAgentLogModel.id == log_id)
        )
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def find_by_agent_id(self, agent_id: str) -> List[AIAgentLog]:
        """Find AI agent logs by agent ID."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AIAgentLogModel).where(AIAgentLogModel.agent_id == agent_id)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def find_by_status(self, status: str) -> List[AIAgentLog]:
        """Find AI agent logs by status."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AIAgentLogModel).where(AIAgentLogModel.status == status)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[AIAgentLog]:
        """List all AI agent logs with pagination."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AIAgentLogModel).offset(skip).limit(limit)
        )
        models = result.scalars().all()
        return [self._to_domain(model) for model in models]

    async def update(self, log: AIAgentLog) -> AIAgentLog:
        """Update an existing AI agent log."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AIAgentLogModel).where(
                AIAgentLogModel.id == getattr(log, "id", None)
            )
        )
        model = result.scalar_one_or_none()
        if model:
            model.agent_id = log.agent_id
            model.agent_name = log.agent_name
            model.status = log.status
            model.action_type = log.action_type
            model.description = log.description
            model.result = log.result
            model.error = log.error
            model.duration_seconds = log.duration_seconds
            await session.flush()
            await session.refresh(model)
            return self._to_domain(model)
        return log

    async def delete(self, log_id: int) -> bool:
        """Delete an AI agent log."""
        session = self.unit_of_work.session
        result = await session.execute(
            select(AIAgentLogModel).where(AIAgentLogModel.id == log_id)
        )
        model = result.scalar_one_or_none()
        if model:
            await session.delete(model)
            return True
        return False

    def _to_domain(self, model: AIAgentLogModel) -> AIAgentLog:
        """Convert model to domain entity."""
        return AIAgentLog(
            id=model.id,  # int (BigInt PK)
            agent_id=model.agent_id,
            agent_name=model.agent_name,
            status=model.status,
            action_type=model.action_type,
            description=model.description,
            result=model.result,
            error=model.error,
            duration_seconds=model.duration_seconds,
            created_at=model.created_at,
        )
