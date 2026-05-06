"""Escalation Rules API Router."""

from typing import Optional, TYPE_CHECKING

from fastapi import APIRouter, Depends, Query, HTTPException, status, Request
from loguru import logger

from app.domain.escalation_rules.entities import EscalationStatus, EscalationTrigger

if TYPE_CHECKING:
    from app.application.escalation_rules.dto.request import (
        ListEscalationRulesDTO,
        GetEscalationRuleDTO,
        CreateEscalationRuleRequestDTO,
        UpdateEscalationRuleRequestDTO,
        DeleteEscalationRuleDTO,
        TestEscalationRuleDTO,
        TriggerEscalationRequestDTO,
    )
    from app.application.escalation_rules.dto.response import (
        EscalationRuleResponseDTO,
        EscalationRuleListResponseDTO,
        TriggerEscalationDTO,
        EscalationRuleTestResponseDTO,
    )

# Import actual types for runtime
from app.application.escalation_rules.dto.request import (
    ListEscalationRulesDTO,
    GetEscalationRuleDTO,
    CreateEscalationRuleRequestDTO,
    UpdateEscalationRuleRequestDTO,
    DeleteEscalationRuleDTO,
    TestEscalationRuleDTO,
    TriggerEscalationRequestDTO,
)
from app.application.escalation_rules.dto.response import (
    EscalationRuleResponseDTO,
    EscalationRuleListResponseDTO,
    TriggerEscalationDTO,
    EscalationRuleTestResponseDTO,
)

# Import dependencies
from app.presentation.v1.escalation_rules.dependencies import (
    list_escalation_rules_use_case,
    create_escalation_rule_use_case,
    get_escalation_rule_use_case,
    update_escalation_rule_use_case,
    delete_escalation_rule_use_case,
    test_escalation_rule_use_case,
    trigger_escalation_use_case,
)

router = APIRouter(
    prefix="/escalation-rules",
    tags=[" Escalation Rules"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)


@router.get(
    "/",
    response_model=EscalationRuleListResponseDTO,
    operation_id="list_escalation_rules",
    summary="List escalation rules",
    description="List all escalation rules with pagination and filtering options",
)
async def list_escalation_rules(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    notification_rule_id: Optional[int] = Query(
        None, description="Filter by notification rule ID"
    ),
    status: Optional[EscalationStatus] = Query(None, description="Filter by status"),
    trigger: Optional[EscalationTrigger] = Query(
        None, description="Filter by trigger type"
    ),
    search: Optional[str] = Query(
        None, description="Search in rule name or description"
    ),
    organization_id: Optional[int] = Query(
        None, description="Filter by organization ID"
    ),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    request: Request = None,
    use_case=Depends(list_escalation_rules_use_case),
) -> EscalationRuleListResponseDTO:
    """
    List escalation rules with pagination and filtering.

    - **page**: Page number (default: 1)
    - **limit**: Items per page (default: 20, max: 100)
    - **notification_rule_id**: Filter by notification rule ID
    - **status**: Filter by status
    - **trigger**: Filter by trigger type
    - **search**: Search in rule name or description
    - **organization_id**: Filter by organization ID
    - **is_active**: Filter by active status
    """
    # Get current user from request state (populated by AuthContextMiddleware)
    current_user = request.state.current_user

    try:
        dto = ListEscalationRulesDTO(
            page=page,
            limit=limit,
            notification_rule_id=notification_rule_id,
            status=status,
            trigger=trigger,
            search=search,
            organization_id=organization_id,
            is_active=is_active,
        )

        logger.info(
            "Listing escalation rules with filters",
            extra={
                "page": page,
                "limit": limit,
                "notification_rule_id": notification_rule_id,
                "status": status.value if status else None,
                "trigger": trigger.value if trigger else None,
                "organization_id": organization_id,
                "user_id": current_user.id if current_user else None,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(dto=dto, current_user=current_user)

        logger.info(
            f"Successfully retrieved {len(result.rules)} escalation rules",
            extra={
                "total": result.total,
                "page": page,
                "user_id": current_user.id,
            },
        )

        return result

    except Exception as e:
        logger.error(
            f"Error listing escalation rules: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve escalation rules",
        )


@router.get(
    "/{rule_id}",
    response_model=EscalationRuleResponseDTO,
    operation_id="get_escalation_rule_by_id",
    summary="Get escalation rule by ID",
    description="Get details of a specific escalation rule",
)
async def get_escalation_rule(
    rule_id: int,
    include_conditions: bool = Query(True, description="Include rule conditions"),
    include_actions: bool = Query(True, description="Include rule actions"),
    include_history: bool = Query(False, description="Include execution history"),
    request: Request = None,
    use_case=Depends(get_escalation_rule_use_case),
) -> EscalationRuleResponseDTO:
    """
    Get a specific escalation rule by ID.

    - **rule_id**: Escalation rule ID
    - **include_conditions**: Include rule conditions
    - **include_actions**: Include rule actions
    - **include_history**: Include execution history
    """
    # Get current user from request state
    current_user = request.state.current_user

    try:
        dto = GetEscalationRuleDTO(
            rule_id=rule_id,
            include_conditions=include_conditions,
            include_actions=include_actions,
            include_history=include_history,
        )

        logger.info(
            f"Retrieving escalation rule with ID {rule_id}",
            extra={
                "rule_id": rule_id,
                "include_conditions": include_conditions,
                "include_actions": include_actions,
                "include_history": include_history,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(dto=dto, current_user=current_user)

        logger.info(
            f"Successfully retrieved escalation rule with ID {rule_id}",
            extra={
                "rule_id": rule_id,
                "rule_name": result.name,
                "user_id": current_user.id,
            },
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error retrieving escalation rule {rule_id}: {str(e)}",
            extra={
                "rule_id": rule_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve escalation rule",
        )


@router.post(
    "/",
    response_model=EscalationRuleResponseDTO,
    operation_id="create_escalation_rule",
    status_code=status.HTTP_201_CREATED,
    summary="Create escalation rule",
    description="Create a new escalation rule",
)
async def create_escalation_rule(
    rule: CreateEscalationRuleRequestDTO,
    request: Request,
    use_case=Depends(create_escalation_rule_use_case),
) -> EscalationRuleResponseDTO:
    """
    Create a new escalation rule.

    - **name**: Rule name
    - **description**: Rule description
    - **notification_rule_id**: Associated notification rule ID
    - **trigger**: Trigger type
    - **conditions**: Trigger conditions
    - **actions**: Escalation actions
    - **priority**: Rule priority (1-10)
    - **timeout_minutes**: Timeout in minutes
    - **max_escalations**: Maximum escalation levels
    - **organization_id**: Organization ID
    - **is_active**: Whether the rule is active
    """
    try:
        logger.info(
            f"Creating escalation rule: {rule.name}",
            extra={
                "rule_name": rule.name,
                "trigger": rule.trigger.value,
                "priority": rule.priority,
                "organization_id": rule.organization_id,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(dto=rule, current_user=current_user)

        logger.info(
            f"Successfully created escalation rule with ID {result.id}",
            extra={
                "rule_id": result.id,
                "rule_name": result.name,
                "user_id": current_user.id,
            },
        )

        return result

    except Exception as e:
        logger.error(
            f"Error creating escalation rule: {str(e)}",
            extra={
                "rule_name": rule.name,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create escalation rule",
        )


@router.put(
    "/{rule_id}",
    response_model=EscalationRuleResponseDTO,
    operation_id="update_escalation_rule",
    summary="Update escalation rule",
    description="Update an existing escalation rule",
)
async def update_escalation_rule(
    rule_id: int,
    rule: UpdateEscalationRuleRequestDTO,
    request: Request,
    use_case=Depends(update_escalation_rule_use_case),
) -> EscalationRuleResponseDTO:
    """
    Update an existing escalation rule.

    - **rule_id**: Escalation rule ID
    - **name**: Updated rule name
    - **description**: Updated rule description
    - **notification_rule_id**: Updated notification rule ID
    - **conditions**: Updated trigger conditions
    - **actions**: Updated escalation actions
    - **priority**: Updated rule priority
    - **timeout_minutes**: Updated timeout in minutes
    - **max_escalations**: Updated maximum escalation levels

    """
    try:
        logger.info(
            f"Updating escalation rule with ID {rule_id}",
            extra={
                "rule_id": rule_id,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(
            rule_id=rule_id, dto=rule, current_user=current_user
        )

        logger.info(
            f"Successfully updated escalation rule with ID {rule_id}",
            extra={
                "rule_id": rule_id,
                "rule_name": result.name,
                "user_id": current_user.id,
            },
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error updating escalation rule {rule_id}: {str(e)}",
            extra={
                "rule_id": rule_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update escalation rule",
        )


@router.delete("/{rule_id}", response_model=dict)
async def delete_escalation_rule(
    rule_id: int,
    reason: Optional[str] = Query(None, description="Reason for deletion"),
    force_delete: bool = Query(
        False, description="Force delete even if rule is in use"
    ),
    request: Request = None,
    use_case=Depends(delete_escalation_rule_use_case),
) -> dict:
    """
    Delete an escalation rule.

    - **rule_id**: Escalation rule ID
    - **reason**: Reason for deletion
    - **force_delete**: Force delete even if rule is in use
    """
    # Get current user from request state
    current_user = request.state.current_user

    try:
        dto = DeleteEscalationRuleDTO(
            rule_id=rule_id,
            reason=reason,
            force_delete=force_delete,
        )

        logger.info(
            f"Deleting escalation rule with ID {rule_id}",
            extra={
                "rule_id": rule_id,
                "force_delete": force_delete,
                "reason": reason,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(rule_id=str(rule_id), current_user=current_user)

        logger.info(
            f"Successfully deleted escalation rule with ID {rule_id}",
            extra={
                "rule_id": rule_id,
                "user_id": current_user.id,
            },
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error deleting escalation rule {rule_id}: {str(e)}",
            extra={
                "rule_id": rule_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete escalation rule",
        )


@router.post(
    "/{rule_id}/test",
    operation_id="test_escalation_rule",
    summary="Test escalation rule",
    description="Test an escalation rule with sample event data",
)
async def test_escalation_rule(
    rule_id: int,
    test_request: TestEscalationRuleDTO,
    request: Request = None,
    use_case=Depends(test_escalation_rule_use_case),
) -> EscalationRuleTestResponseDTO:
    """
    Test an escalation rule with sample event data.

    - **rule_id**: Escalation rule ID
    - **test_data**: Test data for trigger evaluation
    - **dry_run**: Perform dry run without executing actions
    """
    try:
        logger.info(
            f"Testing escalation rule with ID {rule_id}",
            extra={
                "rule_id": rule_id,
                "dry_run": test_request.dry_run,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(
            rule_id=rule_id, dto=test_request, current_user=current_user
        )

        logger.info(
            f"Successfully tested escalation rule with ID {rule_id}",
            extra={
                "rule_id": rule_id,
                "test_result": result.result
                if hasattr(result, "result")
                else "unknown",
                "user_id": current_user.id,
            },
        )

        return result

    except Exception as e:
        logger.error(
            f"Error testing escalation rule {rule_id}: {str(e)}",
            extra={
                "rule_id": rule_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to test escalation rule",
        )


@router.post(
    "/{rule_id}/trigger",
    operation_id="trigger_escalation_rule",
    summary="Trigger escalation rule",
    description="Manually trigger an escalation rule",
)
async def trigger_escalation_rule(
    rule_id: int,
    trigger_request: TriggerEscalationRequestDTO,
    request: Request = None,
    use_case=Depends(trigger_escalation_use_case),
) -> TriggerEscalationDTO:
    """
    Manually trigger an escalation rule.

    - **rule_id**: Escalation rule ID
    - **trigger_data**: Trigger data
    - **context**: Additional context
    - **bypass_conditions**: Bypass rule conditions
    """
    try:
        logger.info(
            f"Manually triggering escalation rule with ID {rule_id}",
            extra={
                "rule_id": rule_id,
                "bypass_conditions": trigger_request.bypass_conditions,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(
            rule_id=rule_id, dto=trigger_request, current_user=current_user
        )

        logger.info(
            f"Successfully triggered escalation rule with ID {rule_id}",
            extra={
                "rule_id": rule_id,
                "escalation_id": result.id if hasattr(result, "id") else None,
                "user_id": current_user.id,
            },
        )

        return result

    except Exception as e:
        logger.error(
            f"Error triggering escalation rule {rule_id}: {str(e)}",
            extra={
                "rule_id": rule_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to trigger escalation rule",
        )


@router.get(
    "/triggers",
    response_model=list[dict],
    operation_id="list_escalation_triggers",
    summary="List available triggers",
    description="Get a list of all available escalation trigger types",
)
async def list_escalation_triggers(
    request: Request = None,
) -> list[dict]:
    """
    List all available escalation triggers.
    """
    try:
        logger.info(
            "Retrieving escalation triggers list",
            extra={
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        triggers = [
            {"id": trigger.value, "name": trigger.name.replace("_", " ").title()}
            for trigger in EscalationTrigger
        ]

        logger.info(
            f"Successfully retrieved {len(triggers)} escalation triggers",
            extra={
                "trigger_count": len(triggers),
                "user_id": current_user.id,
            },
        )

        return triggers

    except Exception as e:
        logger.error(
            f"Error retrieving escalation triggers: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve escalation triggers",
        )


@router.get(
    "/statuses",
    response_model=list[dict],
    operation_id="list_escalation_statuses",
    summary="List available statuses",
    description="Get a list of all available escalation statuses",
)
async def list_escalation_statuses(
    request: Request = None,
) -> list[dict]:
    """
    List all available escalation statuses.
    """
    try:
        logger.info(
            "Retrieving escalation statuses list",
            extra={
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        statuses = [
            {"id": status.value, "name": status.name.replace("_", " ").title()}
            for status in EscalationStatus
        ]

        logger.info(
            f"Successfully retrieved {len(statuses)} escalation statuses",
            extra={
                "status_count": len(statuses),
                "user_id": current_user.id,
            },
        )

        return statuses

    except Exception as e:
        logger.error(
            f"Error retrieving escalation statuses: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve escalation statuses",
        )
