"""Audit Logs API Router."""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Query, HTTPException, status
from pydantic import BaseModel

from app.domain.enums.audit import (
    AuditTargetTypeEnum,
    AuditActionEnum,
    AuditSeverityEnum,
)


# Pydantic models for request/response
class AuditLogResponseDTO(BaseModel):
    id: int
    user_id: Optional[int]
    action: str
    target_type: str
    target_id: Optional[str]
    ip_address: Optional[str]
    user_agent: Optional[str]
    severity: str
    details: Optional[dict] = None
    created_at: datetime
    updated_at: datetime


class AuditLogListResponseDTO(BaseModel):
    logs: List[AuditLogResponseDTO]
    total: int
    page: int
    limit: int


router = APIRouter(
    prefix="/audit-logs",
    tags=[" Audit Logs"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
    },
)


@router.get("/", response_model=AuditLogListResponseDTO)
async def list_audit_logs(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user_id: Optional[int] = Query(None),
    action: Optional[str] = Query(None),
    target_type: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
) -> AuditLogListResponseDTO:
    """
    List audit logs with pagination and filtering.

    - **page**: Page number (default: 1)
    - **limit**: Items per page (default: 20, max: 100)
    - **user_id**: Filter by specific user ID
    - **action**: Filter by action type
    - **target_type**: Filter by target type
    - **severity**: Filter by severity level
    - **start_date**: Filter logs after this date
    - **end_date**: Filter logs before this date
    """
    # TODO: Implement actual use case integration using existing AuditLogModel
    # Use existing CleanupAuditLogsUseCase and CheckAuditLogsUseCase
    return AuditLogListResponseDTO(logs=[], total=0, page=page, limit=limit)


@router.get("/{log_id}", response_model=AuditLogResponseDTO)
async def get_audit_log(log_id: int) -> AuditLogResponseDTO:
    """
    Get a specific audit log by ID.
    """
    # TODO: Implement actual use case integration using AuditLogModel
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint not yet implemented",
    )


@router.delete("/cleanup", status_code=status.HTTP_204_NO_CONTENT)
async def cleanup_old_audit_logs(
    days: int = Query(90, ge=1, description="Delete logs older than this many days")
) -> None:
    """
    Clean up audit logs older than specified days.

    Uses existing CleanupAuditLogsUseCase.
    """
    # TODO: Integrate with existing CleanupAuditLogsUseCase
    pass


@router.get("/stats/summary")
async def get_audit_log_stats() -> dict:
    """
    Get audit log statistics summary.

    Uses existing CheckAuditLogsUseCase for monitoring.
    """
    # TODO: Integrate with existing CheckAuditLogsUseCase
    return {
        "total_logs": 0,
        "today_logs": 0,
        "this_week_logs": 0,
        "this_month_logs": 0,
        "top_actions": [],
        "top_users": [],
    }


@router.get("/enums/actions")
async def list_audit_actions() -> dict:
    """
    List all available audit actions.
    """
    return {
        "actions": [
            {
                "value": action.value,
                "description": action.value.replace("_", " ").title(),
            }
            for action in AuditActionEnum
        ]
    }


@router.get("/enums/target-types")
async def list_target_types() -> dict:
    """
    List all available target types.
    """
    return {
        "target_types": [
            {"value": tt.value, "description": tt.value.replace("_", " ").title()}
            for tt in AuditTargetTypeEnum
        ]
    }


@router.get("/enums/severities")
async def list_severities() -> dict:
    """
    List all available severity levels.
    """
    return {
        "severities": [
            {"value": sev.value, "description": sev.value.replace("_", " ").title()}
            for sev in AuditSeverityEnum
        ]
    }
