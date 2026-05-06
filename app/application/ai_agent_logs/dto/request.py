"""Request DTOs for AI Agent Logs API."""

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, field_validator, ValidationInfo

from app.domain.ai_agent_logs.value_objects import LogLevel, AgentType


class CreateAgentLogDTO(BaseModel):
    """DTO for creating a new AI agent log entry."""

    agent_id: str = Field(..., description="Unique identifier for the AI agent")
    message: str = Field(..., description="Log message content")
    level: LogLevel = Field(..., description="Log level (info, warning, error, debug)")
    agent_type: AgentType = Field(..., description="Type of AI agent")
    session_id: Optional[str] = Field(None, description="Session identifier")
    user_id: Optional[int] = Field(None, description="User ID associated with the log")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    raw_data: Optional[Dict[str, Any]] = Field(None, description="Raw log data")

    @field_validator("message")
    @classmethod
    def validate_message(cls, v):
        if not v or not v.strip():
            raise ValueError("Message cannot be empty")
        if len(v) > 10000:
            raise ValueError("Message too long (max 10000 characters)")
        return v.strip()

    @field_validator("agent_id")
    @classmethod
    def validate_agent_id(cls, v):
        if not v or not v.strip():
            raise ValueError("Agent ID cannot be empty")
        return v.strip()


class ListAgentLogsDTO(BaseModel):
    """DTO for listing AI agent logs with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    agent_id: Optional[str] = Field(None, description="Filter by specific agent ID")
    level: Optional[LogLevel] = Field(None, description="Filter by log level")
    agent_type: Optional[AgentType] = Field(None, description="Filter by agent type")
    session_id: Optional[str] = Field(None, description="Filter by session ID")
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    search: Optional[str] = Field(None, description="Search in message content")
    start_date: Optional[datetime] = Field(
        None, description="Filter logs after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter logs before this date"
    )
    include_metadata: bool = Field(True, description="Include metadata in response")
    include_raw_data: bool = Field(False, description="Include raw data in response")

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 3:
            raise ValueError("Search term must be at least 3 characters")
        return v

    @field_validator("end_date")
    @classmethod
    def validate_date_range(cls, v, info: ValidationInfo):
        if v and "start_date" in info.data and info.data["start_date"]:
            if v < info.data["start_date"]:
                raise ValueError("End date must be after start date")
        return v


class GetAgentLogDTO(BaseModel):
    """DTO for retrieving a specific AI agent log."""

    log_id: int = Field(..., description="Log entry ID")
    include_metadata: bool = Field(True, description="Include metadata in response")
    include_raw_data: bool = Field(False, description="Include raw data in response")


class UpdateAgentLogDTO(BaseModel):
    """DTO for updating an AI agent log entry."""

    message: Optional[str] = Field(None, description="Updated log message")
    level: Optional[LogLevel] = Field(None, description="Updated log level")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Updated metadata")

    @field_validator("message")
    @classmethod
    def validate_message(cls, v):
        if v is not None:
            if not v or not v.strip():
                raise ValueError("Message cannot be empty")
            if len(v) > 10000:
                raise ValueError("Message too long (max 10000 characters)")
            return v.strip()
        return v


class DeleteAgentLogDTO(BaseModel):
    """DTO for deleting an AI agent log entry."""

    log_id: int = Field(..., description="Log entry ID")
    reason: Optional[str] = Field(None, description="Reason for deletion")
    hard_delete: bool = Field(
        False, description="Perform hard delete instead of soft delete"
    )

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v):
        if v and len(v) > 500:
            raise ValueError("Reason too long (max 500 characters)")
        return v
