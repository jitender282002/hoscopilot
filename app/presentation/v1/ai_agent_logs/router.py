"""AI Agent Logs API Router."""

from datetime import datetime
from typing import Optional, TYPE_CHECKING

from fastapi import APIRouter, Depends, Query, HTTPException, status, Request
from loguru import logger

if TYPE_CHECKING:
    from app.application.ai_agent_logs.dto.request import (
        CreateAgentLogDTO,
        ListAgentLogsDTO,
        GetAgentLogDTO,
        UpdateAgentLogDTO,
        DeleteAgentLogDTO,
    )
    from app.application.ai_agent_logs.dto.response import (
        AgentLogResponseDTO,
        AgentLogListResponseDTO,
        CreateAgentLogResponseDTO,
        UpdateAgentLogResponseDTO,
        DeleteAgentLogResponseDTO,
    )
    from app.domain.ai_agent_logs.value_objects import LogLevel, AgentType

# Import actual types for runtime
from app.application.ai_agent_logs.dto.request import (
    CreateAgentLogDTO,
    ListAgentLogsDTO,
    GetAgentLogDTO,
    UpdateAgentLogDTO,
    DeleteAgentLogDTO,
)
from app.application.ai_agent_logs.dto.response import (
    AgentLogResponseDTO,
    AgentLogListResponseDTO,
    CreateAgentLogResponseDTO,
    UpdateAgentLogResponseDTO,
    DeleteAgentLogResponseDTO,
)
from app.domain.ai_agent_logs.value_objects import LogLevel, AgentType

# Import dependencies
from app.presentation.v1.ai_agent_logs.dependencies import (
    create_agent_log_use_case,
    list_agent_logs_use_case,
    get_agent_log_use_case,
    update_agent_log_use_case,
    delete_agent_log_use_case,
    get_agent_log_stats_use_case,
)


router = APIRouter(
    prefix="/ai-agent-logs",
    tags=[" AI Agent Logs"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)


@router.post(
    "/", response_model=CreateAgentLogResponseDTO, status_code=status.HTTP_201_CREATED
)
async def create_agent_log(
    payload: CreateAgentLogDTO,
    request: Request,
    use_case=Depends(create_agent_log_use_case),
) -> CreateAgentLogResponseDTO:
    """
    Create a new AI agent log entry.

    - **agent_id**: Unique identifier for the AI agent
    - **message**: Log message content
    - **level**: Log level (info, warning, error, debug)
    - **agent_type**: Type of AI agent
    - **session_id**: Optional session identifier
    - **user_id**: Optional user ID associated with the log
    - **metadata**: Optional additional metadata
    - **raw_data**: Optional raw log data
    """
    try:
        logger.info(
            f"Creating AI agent log for agent {payload.agent_id}",
            extra={
                "agent_id": payload.agent_id,
                "level": payload.level.value,
                "agent_type": payload.agent_type.value,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(dto=payload, current_user=current_admin)

        logger.info(
            f"Successfully created AI agent log with ID {result.log.id}",
            extra={
                "log_id": result.log.id,
                "agent_id": payload.agent_id,
                "user_id": current_user.id,
            },
        )

        return result

    except Exception as e:
        logger.error(
            f"Error creating AI agent log: {str(e)}",
            extra={
                "agent_id": payload.agent_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create AI agent log",
        )


@router.get("/", response_model=AgentLogListResponseDTO)
async def list_agent_logs(
    page: int = Query(1, ge=1, description="Page number (default: 1)"),
    limit: int = Query(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    ),
    agent_id: Optional[str] = Query(None, description="Filter by specific agent ID"),
    level: Optional[LogLevel] = Query(None, description="Filter by log level"),
    agent_type: Optional[AgentType] = Query(None, description="Filter by agent type"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    search: Optional[str] = Query(None, description="Search in message content"),
    start_date: Optional[datetime] = Query(
        None, description="Filter logs after this date"
    ),
    end_date: Optional[datetime] = Query(
        None, description="Filter logs before this date"
    ),
    include_metadata: bool = Query(True, description="Include metadata in response"),
    include_raw_data: bool = Query(False, description="Include raw data in response"),
    request: Request = None,
    use_case=Depends(list_agent_logs_use_case),
) -> AgentLogListResponseDTO:
    """
    List AI agent logs with pagination and filtering.

    - **page**: Page number (default: 1)
    - **limit**: Items per page (default: 20, max: 100)
    - **agent_id**: Filter by specific agent ID
    - **level**: Filter by log level (info, warning, error, debug)
    - **agent_type**: Filter by agent type
    - **session_id**: Filter by session ID
    - **user_id**: Filter by user ID
    - **search**: Search in message content
    - **start_date**: Filter logs after this date
    - **end_date**: Filter logs before this date
    - **include_metadata**: Include metadata in response
    - **include_raw_data**: Include raw data in response
    """
    try:
        dto = ListAgentLogsDTO(
            page=page,
            limit=limit,
            agent_id=agent_id,
            level=level,
            agent_type=agent_type,
            session_id=session_id,
            user_id=user_id,
            search=search,
            start_date=start_date,
            end_date=end_date,
            include_metadata=include_metadata,
            include_raw_data=include_raw_data,
        )

        logger.info(
            "Listing AI agent logs with filters",
            extra={
                "page": page,
                "limit": limit,
                "agent_id": agent_id,
                "level": level.value if level else None,
                "agent_type": agent_type.value if agent_type else None,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(dto=dto, current_user=current_admin)

        logger.info(
            f"Successfully retrieved {len(result.logs)} AI agent logs",
            extra={
                "total": result.total,
                "page": page,
                "user_id": current_user.id,
            },
        )

        return result

    except Exception as e:
        logger.error(
            f"Error listing AI agent logs: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI agent logs",
        )


@router.get("/{log_id}", response_model=AgentLogResponseDTO)
async def get_agent_log(
    log_id: int,
    include_metadata: bool = Query(True, description="Include metadata in response"),
    include_raw_data: bool = Query(False, description="Include raw data in response"),
    request: Request = None,
    use_case=Depends(get_agent_log_use_case),
) -> AgentLogResponseDTO:
    """
    Get a specific AI agent log by ID.

    - **log_id**: ID of the log entry to retrieve
    - **include_metadata**: Include metadata in response
    - **include_raw_data**: Include raw data in response
    """
    try:
        dto = GetAgentLogDTO(
            log_id=log_id,
            include_metadata=include_metadata,
            include_raw_data=include_raw_data,
        )

        logger.info(
            f"Retrieving AI agent log with ID {log_id}",
            extra={
                "log_id": log_id,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(dto=dto, current_user=current_admin)

        logger.info(
            f"Successfully retrieved AI agent log with ID {log_id}",
            extra={
                "log_id": log_id,
                "agent_id": result.agent_id,
                "user_id": current_user.id,
            },
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error retrieving AI agent log {log_id}: {str(e)}",
            extra={
                "log_id": log_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI agent log",
        )


@router.put("/{log_id}", response_model=UpdateAgentLogResponseDTO)
async def update_agent_log(
    log_id: int,
    payload: UpdateAgentLogDTO,
    request: Request,
    use_case=Depends(update_agent_log_use_case),
) -> UpdateAgentLogResponseDTO:
    """
    Update an AI agent log entry.

    - **log_id**: ID of the log entry to update
    - **message**: Updated log message
    - **level**: Updated log level
    - **metadata**: Updated metadata
    """
    try:
        logger.info(
            f"Updating AI agent log with ID {log_id}",
            extra={
                "log_id": log_id,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(
            log_id=log_id, dto=payload, current_user=current_admin
        )

        logger.info(
            f"Successfully updated AI agent log with ID {log_id}",
            extra={
                "log_id": log_id,
                "agent_id": result.log.agent_id,
                "user_id": current_user.id,
            },
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error updating AI agent log {log_id}: {str(e)}",
            extra={
                "log_id": log_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update AI agent log",
        )


@router.delete("/{log_id}", response_model=DeleteAgentLogResponseDTO)
async def delete_agent_log(
    log_id: int,
    reason: Optional[str] = Query(None, description="Reason for deletion"),
    hard_delete: bool = Query(
        False, description="Perform hard delete instead of soft delete"
    ),
    request: Request = None,
    use_case=Depends(delete_agent_log_use_case),
) -> DeleteAgentLogResponseDTO:
    """
    Delete an AI agent log entry.

    - **log_id**: ID of the log entry to delete
    - **reason**: Reason for deletion
    - **hard_delete**: Perform hard delete instead of soft delete
    """
    try:
        dto = DeleteAgentLogDTO(
            log_id=log_id,
            reason=reason,
            hard_delete=hard_delete,
        )

        logger.info(
            f"Deleting AI agent log with ID {log_id}",
            extra={
                "log_id": log_id,
                "hard_delete": hard_delete,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(dto=dto, current_user=current_admin)

        logger.info(
            f"Successfully deleted AI agent log with ID {log_id}",
            extra={
                "log_id": log_id,
                "hard_delete": hard_delete,
                "user_id": current_user.id,
            },
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error deleting AI agent log {log_id}: {str(e)}",
            extra={
                "log_id": log_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete AI agent log",
        )


@router.get("/stats/summary", response_model=dict)
async def get_agent_log_stats(
    agent_id: Optional[str] = Query(None, description="Filter by specific agent ID"),
    level: Optional[LogLevel] = Query(None, description="Filter by log level"),
    agent_type: Optional[AgentType] = Query(None, description="Filter by agent type"),
    start_date: Optional[datetime] = Query(
        None, description="Filter logs after this date"
    ),
    end_date: Optional[datetime] = Query(
        None, description="Filter logs before this date"
    ),
    request: Request = None,
    use_case=Depends(get_agent_log_stats_use_case),
) -> dict:
    """
    Get AI agent logs statistics.

    - **agent_id**: Filter by specific agent ID
    - **level**: Filter by log level
    - **agent_type**: Filter by agent type
    - **start_date**: Filter logs after this date
    - **end_date**: Filter logs before this date
    """
    try:
        logger.info(
            "Retrieving AI agent logs statistics",
            extra={
                "agent_id": agent_id,
                "level": level.value if level else None,
                "agent_type": agent_type.value if agent_type else None,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

        result = await use_case.execute(
            agent_id=agent_id,
            level=level,
            agent_type=agent_type,
            start_date=start_date,
            end_date=end_date,
            current_user=current_admin,
        )

        logger.info(
            "Successfully retrieved AI agent logs statistics",
            extra={
                "user_id": current_user.id,
            },
        )

        return result

    except Exception as e:
        logger.error(
            f"Error retrieving AI agent logs statistics: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI agent logs statistics",
        )
