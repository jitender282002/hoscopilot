"""Response DTOs for AI Agent Logs API."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.domain.ai_agent_logs.value_objects import LogLevel, AgentType


class AgentLogResponseDTO(BaseModel):
    """DTO for AI agent log response."""

    id: int = Field(..., description="Log entry ID")
    agent_id: str = Field(..., description="Unique identifier for the AI agent")
    message: str = Field(..., description="Log message content")
    level: LogLevel = Field(..., description="Log level")
    agent_type: AgentType = Field(..., description="Type of AI agent")
    session_id: Optional[str] = Field(None, description="Session identifier")
    user_id: Optional[int] = Field(None, description="User ID associated with the log")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    raw_data: Optional[Dict[str, Any]] = Field(None, description="Raw log data")
    timestamp: datetime = Field(..., description="Log entry timestamp")
    created_at: datetime = Field(..., description="Entry creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    deleted_at: Optional[datetime] = Field(None, description="Soft deletion timestamp")


class AgentLogListResponseDTO(BaseModel):
    """DTO for paginated AI agent logs response."""

    logs: List[AgentLogResponseDTO] = Field(..., description="List of log entries")
    total: int = Field(..., description="Total number of log entries")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there are more pages")
    has_prev: bool = Field(..., description="Whether there are previous pages")


class CreateAgentLogResponseDTO(BaseModel):
    """DTO for create agent log response."""

    log: AgentLogResponseDTO = Field(..., description="Created log entry")
    message: str = Field(..., description="Success message")


class UpdateAgentLogResponseDTO(BaseModel):
    """DTO for update agent log response."""

    log: AgentLogResponseDTO = Field(..., description="Updated log entry")
    message: str = Field(..., description="Success message")


class DeleteAgentLogResponseDTO(BaseModel):
    """DTO for delete agent log response."""

    message: str = Field(..., description="Success message")
    log_id: int = Field(..., description="ID of deleted log entry")
    hard_delete: bool = Field(..., description="Whether hard delete was performed")


class AgentLogStatsResponseDTO(BaseModel):
    """DTO for agent log statistics response."""

    total_logs: int = Field(..., description="Total number of logs")
    logs_by_level: Dict[str, int] = Field(..., description="Log count by level")
    logs_by_agent: Dict[str, int] = Field(..., description="Log count by agent")
    logs_by_type: Dict[str, int] = Field(..., description="Log count by agent type")
    date_range: Dict[str, datetime] = Field(..., description="Date range of logs")
