"""AI Agent Logs service."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from app.domain.ai_agent_logs.entities import AIAgentLog
from app.domain.ai_agent_logs.value_objects import LogLevel


class AIAgentLogsService:
    """AI Agent Logs service providing a unified interface for AI agent log operations."""

    def __init__(
        self,
        create_log: Any,
        get_log: Any,
        list_logs: Any,
        cleanup: Any,
        logger: Any,
    ):
        self.create_log = create_log
        self.get_log = get_log
        self.list_logs = list_logs
        self.cleanup = cleanup
        self.logger = logger

    async def create_agent_log(self, log_data: Dict[str, Any]) -> AIAgentLog:
        """Create a new AI agent log entry."""
        return await self.create_log.execute(log_data)

    async def get_agent_log(self, log_id: str) -> Optional[AIAgentLog]:
        """Get an AI agent log by ID."""
        return await self.get_log.execute(log_id)

    async def list_agent_logs(
        self,
        agent_id: Optional[str] = None,
        session_id: Optional[str] = None,
        log_level: Optional[str] = None,
        agent_type: Optional[str] = None,
        user_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AIAgentLog]:
        """List AI agent logs with filtering and pagination."""
        return await self.list_logs.execute(
            agent_id=agent_id,
            session_id=session_id,
            log_level=log_level,
            agent_type=agent_type,
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )

    async def cleanup_old_logs(self, retention_days: int) -> int:
        """Clean up old AI agent logs based on retention policy."""
        return await self.cleanup.execute(retention_days)

    async def get_logs_by_session(
        self, session_id: str, limit: int = 100
    ) -> List[AIAgentLog]:
        """Get all logs for a specific session."""
        return await self.list_logs.execute(session_id=session_id, limit=limit)

    async def get_logs_by_agent(
        self, agent_id: str, limit: int = 100
    ) -> List[AIAgentLog]:
        """Get all logs for a specific agent."""
        return await self.list_logs.execute(agent_id=agent_id, limit=limit)

    async def get_error_logs(
        self,
        agent_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        limit: int = 100,
    ) -> List[AIAgentLog]:
        """Get error logs with optional filtering."""
        return await self.list_logs.execute(
            agent_id=agent_id,
            log_level=LogLevel.ERROR.value,
            start_date=start_date,
            limit=limit,
        )

    async def get_log_statistics(
        self,
        agent_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Get statistics about AI agent logs."""
        # Get all logs matching criteria
        logs = await self.list_logs.execute(
            agent_id=agent_id,
            start_date=start_date,
            end_date=end_date,
            limit=10000,  # High limit for statistics
        )

        # Calculate statistics
        total_logs = len(logs)
        log_levels = {}
        agent_types = {}

        for log in logs:
            # Count by log level
            level = log.log_level.value
            log_levels[level] = log_levels.get(level, 0) + 1

            # Count by agent type
            agent_type = log.agent_type.value
            agent_types[agent_type] = agent_types.get(agent_type, 0) + 1

        return {
            "total_logs": total_logs,
            "log_levels": log_levels,
            "agent_types": agent_types,
            "filters_applied": {
                "agent_id": agent_id,
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None,
            },
        }
