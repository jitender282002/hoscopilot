from datetime import datetime
from typing import Any, Optional, List, Dict
from uuid import UUID

from pydantic import Field, field_serializer

from app.application.dtos.base_dto import BaseDTO, PaginatedResponseDTO
from app.domain.enums import (
    AuditActionEnum,
    AuditSeverityEnum,
    AuditTargetTypeEnum as AuditTargetType,
)
from app.domain.enums.user_type import UserType


class ActivityLogEntryDTO(BaseDTO):
    """DTO for audit log entries in API responses."""

    id: int = Field(..., description="Unique identifier for the log entry")
    action: AuditActionEnum = Field(..., description="Action that was performed")
    target_type: AuditTargetType = Field(..., description="Type of the target entity")
    target_id: str = Field(..., description="ID of the target entity")
    actor_id: Optional[str] = Field(
        None, description="ID of the user who performed the action"
    )
    actor_type: Optional[str] = Field(
        None, description="Type of the actor (user, system, etc.)"
    )
    organization_id: Optional[UUID] = Field(
        None, description="ID of the related organization"
    )
    severity: AuditSeverityEnum = Field(
        AuditSeverityEnum.INFO, description="Severity level of the event"
    )
    ip_address: Optional[str] = Field(None, description="IP address of the client")
    user_agent: Optional[str] = Field(
        None, description="User agent string of the client"
    )
    details: Dict[str, Any] = Field(
        default_factory=dict, description="Additional details about the event"
    )
    created_at: datetime = Field(..., description="When the event occurred")

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": 1,
                "action": AuditActionEnum.ADMIN_LOGIN_SUCCESS.value,
                "target_type": AuditTargetType.ADMIN_USER.value,
                "target_id": "123",
                "actor_id": "456",
                "actor_type": UserType.ADMIN.value,
                "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                "severity": AuditSeverityEnum.INFO.value,
                "ip_address": "192.168.1.1",
                "user_agent": "Mozilla/5.0",
                "details": {"key": "value"},
                "created_at": "2023-01-01T00:00:00Z",
                "success": True,
                "message": "Operation successful",
            }
        }
    }

    @field_serializer("created_at")
    def serialize_created_at(self, v: datetime) -> str:
        return v.isoformat()


class AuditLogListResponseDTO(PaginatedResponseDTO):
    """Response DTO for paginated audit log lists."""

    items: List[ActivityLogEntryDTO] = Field(
        default_factory=list, description="List of audit log entries"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [
                    {
                        "id": 1,
                        "action": AuditActionEnum.ADMIN_LOGIN_SUCCESS.value,
                        "target_type": AuditTargetType.ADMIN_USER.value,
                        "target_id": "123",
                        "actor_id": "456",
                        "actor_type": UserType.ADMIN.value,
                        "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                        "severity": AuditSeverityEnum.INFO.value,
                        "ip_address": "192.168.1.1",
                        "user_agent": "Mozilla/5.0",
                        "details": {"key": "value"},
                        "created_at": "2023-01-01T00:00:00Z",
                    }
                ],
                "total": 1,
                "page": 1,
                "page_size": 20,
                "total_pages": 1,
                "success": True,
                "message": "Audit logs retrieved successfully",
            }
        }
    }

    @field_serializer("items")
    def serialize_items(self, items: List[ActivityLogEntryDTO]) -> List[dict]:
        return [item.model_dump(exclude={"success", "message"}) for item in items]
