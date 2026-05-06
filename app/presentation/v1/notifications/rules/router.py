"""Notification Rules API Router."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Query, HTTPException, status, Depends
from . import dependencies

from app.application.notification_rules.dto.response import (
    NotificationRuleResponseDTO,
    NotificationRuleListResponseDTO,
    CreateNotificationRuleDTO,
    UpdateNotificationRuleDTO,
    TestNotificationRuleResponseDTO,
    NotificationRuleTestRequestDTO,
)
from app.domain.notification_rules.entities import (
    NotificationChannel,
    NotificationPriority,
)

router = APIRouter(
    prefix="/notification-rules",
    tags=[" Notifications"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
    },
)


@router.get("/", response_model=NotificationRuleListResponseDTO)
async def list_notification_rules(
    result: NotificationRuleListResponseDTO = Depends(dependencies.list_notification_rules),
) -> NotificationRuleListResponseDTO:
    """
    List notification rules with pagination and filtering.
    """
    return result


@router.get("/{rule_id}", response_model=NotificationRuleResponseDTO)
async def get_notification_rule(
    rule: NotificationRuleResponseDTO = Depends(dependencies.get_notification_rule),
) -> NotificationRuleResponseDTO:
    """
    Get a specific notification rule by ID.
    """
    return rule


@router.post("/", response_model=NotificationRuleResponseDTO)
async def create_notification_rule(
    rule: NotificationRuleResponseDTO = Depends(dependencies.create_notification_rule),
) -> NotificationRuleResponseDTO:
    """
    Create a new notification rule.
    """
    return rule


@router.put("/{rule_id}", response_model=NotificationRuleResponseDTO)
async def update_notification_rule(
    result: NotificationRuleResponseDTO = Depends(dependencies.update_notification_rule)
) -> NotificationRuleResponseDTO:
    """
    Update an existing notification rule.
    """
    return result


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification_rule(
    result: None = Depends(dependencies.delete_notification_rule)
) -> None:
    """
    Delete a notification rule.
    """
    pass


@router.post("/{rule_id}/test", response_model=TestNotificationRuleResponseDTO)
async def test_notification_rule(
    rule_id: int, test_request: NotificationRuleTestRequestDTO
) -> TestNotificationRuleResponseDTO:
    """
    Test a notification rule with sample event data.
    """
    # TODO: Inject and use TestNotificationRuleUseCase
    # from app.bootstrap.notification_rules.container import NotificationRulesContainer
    # use_case = NotificationRulesContainer.test_notification_rule_use_case()
    # return await use_case.execute(rule_id, test_request)
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint not yet implemented",
    )


@router.post("/{rule_id}/toggle")
async def toggle_notification_rule(rule_id: int) -> dict:
    """
    Toggle the active status of a notification rule.
    """
    # TODO: Implement toggle functionality
    return {
        "status": "success",
        "message": "Rule toggle not yet implemented",
        "toggled_at": datetime.now(timezone.utc),
    }


@router.get("/channels")
async def list_notification_channels() -> dict:
    """
    List all available notification channels.
    """
    return {
        "channels": [
            {
                "value": channel.value,
                "description": channel.value.replace("_", " ").title(),
            }
            for channel in NotificationChannel
        ]
    }


@router.get("/priorities")
async def list_notification_priorities() -> dict:
    """
    List all available priority levels.
    """
    return {
        "priorities": [
            {"value": priority.value, "description": priority.value.title()}
            for priority in NotificationPriority
        ]
    }
