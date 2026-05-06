"""Integration Job Runs API Router."""

from datetime import datetime
from typing import Optional, TYPE_CHECKING, Dict, Any

from fastapi import APIRouter, Depends, Query, HTTPException, status, Request
from loguru import logger

if TYPE_CHECKING:
    from app.application.ehr_integrations.job_runs.dto.request import (
        ListIntegrationJobRunsDTO,
        GetIntegrationJobRunDTO,
        CreateIntegrationJobRunDTO,
        UpdateIntegrationJobRunDTO,
        CancelIntegrationJobRunDTO,
        RetryIntegrationJobRunDTO,
    )
    from app.application.ehr_integrations.job_runs.dto.response import (
        IntegrationJobRunResponseDTO,
        IntegrationJobRunListResponseDTO,
        CreateIntegrationJobRunResponseDTO,
        UpdateIntegrationJobRunResponseDTO,
        CancelIntegrationJobRunResponseDTO,
        RetryIntegrationJobRunResponseDTO,
        IntegrationJobRunStatsResponseDTO,
    )

# Import actual types for runtime
from app.application.ehr_integrations.job_runs.dto.request import (
    ListIntegrationJobRunsDTO,
    GetIntegrationJobRunDTO,
    CreateIntegrationJobRunDTO,
    UpdateIntegrationJobRunDTO,
    CancelIntegrationJobRunDTO,
    RetryIntegrationJobRunDTO,
)
from app.application.ehr_integrations.job_runs.dto.response import (
    IntegrationJobRunResponseDTO,
    IntegrationJobRunListResponseDTO,
    CreateIntegrationJobRunResponseDTO,
    UpdateIntegrationJobRunResponseDTO,
    CancelIntegrationJobRunResponseDTO,
    RetryIntegrationJobRunResponseDTO,
    IntegrationJobRunStatsResponseDTO,
)

# Import dependencies
from app.presentation.v1.ehr_integrations.job_runs.dependencies import (
    list_integration_job_runs_use_case,
    get_integration_job_run_use_case,
    create_integration_job_run_use_case,
    update_integration_job_run_use_case,
    cancel_integration_job_run_use_case,
    retry_integration_job_run_use_case,
    get_integration_job_run_stats_use_case,
)


router = APIRouter(
    prefix="/integration-job-runs",
    tags=[" EHR Integrations"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)


@router.get("/", response_model=IntegrationJobRunListResponseDTO)
async def list_integration_job_runs(
    page: int = Query(1, ge=1, description="Page number (default: 1)"),
    limit: int = Query(20, ge=1, le=100, description="Items per page (default: 20, max: 100)"),
    integration_id: Optional[int] = Query(None, description="Filter by integration ID"),
    status: Optional[str] = Query(None, description="Filter by job status"),
    job_type: Optional[str] = Query(None, description="Filter by job type"),
    start_date: Optional[datetime] = Query(None, description="Filter jobs after this date"),
    end_date: Optional[datetime] = Query(None, description="Filter jobs before this date"),
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    search: Optional[str] = Query(None, description="Search in job name or description"),
    request: Request = None,
    use_case=Depends(list_integration_job_runs_use_case),

) -> IntegrationJobRunListResponseDTO:
    """
    List integration job runs with pagination and filtering.

    - **page**: Page number (default: 1)
    - **limit**: Items per page (default: 20, max: 100)
    - **integration_id**: Filter by integration ID
    - **status**: Filter by job status
    - **job_type**: Filter by job type
    - **start_date**: Filter jobs after this date
    - **end_date**: Filter jobs before this date
    - **organization_id**: Filter by organization ID
    - **search**: Search in job name or description
    """
    try:
        dto = ListIntegrationJobRunsDTO(
            page=page,
            limit=limit,
            integration_id=integration_id,
            status=status,
            job_type=job_type,
            start_date=start_date,
            end_date=end_date,
            organization_id=organization_id,
            search=search,
        )

        logger.info(
            "Listing integration job runs with filters",
            extra={
                "page": page,
                "limit": limit,
                "integration_id": integration_id,
                "status": status,
                "job_type": job_type,
                "organization_id": organization_id,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(dto=dto, current_user=current_user)

        logger.info(
            f"Successfully retrieved {len(result.jobs)} integration job runs",
            extra={
                "total": result.total,
                "page": page,
                "user_id": current_user.id,
            }
        )

        return result

    except Exception as e:
        logger.error(
            f"Error listing integration job runs: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve integration job runs"
        )


@router.get("/{job_id}", response_model=IntegrationJobRunResponseDTO)
async def get_integration_job_run(
    job_id: int,
    include_logs: bool = Query(True, description="Include job execution logs"),
    include_metrics: bool = Query(True, description="Include job metrics"),
    include_steps: bool = Query(True, description="Include job execution steps"),
    request: Request = None,
    use_case=Depends(get_integration_job_run_use_case),

) -> IntegrationJobRunResponseDTO:
    """
    Get a specific integration job run by ID.

    - **job_id**: Job run ID
    - **include_logs**: Include job execution logs
    - **include_metrics**: Include job metrics
    - **include_steps**: Include job execution steps
    """
    try:
        dto = GetIntegrationJobRunDTO(
            job_id=job_id,
            include_logs=include_logs,
            include_metrics=include_metrics,
            include_steps=include_steps,
        )

        logger.info(
            f"Retrieving integration job run with ID {job_id}",
            extra={
                "job_id": job_id,
                "include_logs": include_logs,
                "include_metrics": include_metrics,
                "include_steps": include_steps,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(dto=dto, current_user=current_user)

        logger.info(
            f"Successfully retrieved integration job run with ID {job_id}",
            extra={
                "job_id": job_id,
                "job_name": result.job_name,
                "status": result.status,
                "user_id": current_user.id,
            }
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error retrieving integration job run {job_id}: {str(e)}",
            extra={
                "job_id": job_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve integration job run"
        )


@router.post("/", response_model=CreateIntegrationJobRunResponseDTO, status_code=status.HTTP_201_CREATED)
async def create_integration_job_run(
    payload: CreateIntegrationJobRunDTO,
    request: Request,
    use_case=Depends(create_integration_job_run_use_case),

) -> CreateIntegrationJobRunResponseDTO:
    """
    Create a new integration job run.

    - **integration_id**: Integration ID
    - **job_type**: Job type
    - **job_name**: Job name
    - **description**: Job description
    - **config**: Job configuration
    - **parameters**: Job parameters
    - **priority**: Job priority (1-10)
    - **scheduled_at**: Scheduled execution time
    - **timeout_minutes**: Timeout in minutes
    - **retry_count**: Number of retry attempts
    - **organization_id**: Organization ID
    """
    try:
        logger.info(
            f"Creating integration job run: {payload.job_name}",
            extra={
                "job_name": payload.job_name,
                "job_type": payload.job_type,
                "integration_id": payload.integration_id,
                "priority": payload.priority,
                "organization_id": payload.organization_id,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(dto=payload, current_user=current_user)

        logger.info(
            f"Successfully created integration job run with ID {result.job.id}",
            extra={
                "job_id": result.job.id,
                "job_name": result.job.job_name,
                "user_id": current_user.id,
            }
        )

        return result

    except Exception as e:
        logger.error(
            f"Error creating integration job run: {str(e)}",
            extra={
                "job_name": payload.job_name,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create integration job run"
        )


@router.put("/{job_id}", response_model=UpdateIntegrationJobRunResponseDTO)
async def update_integration_job_run(
    job_id: int,
    payload: UpdateIntegrationJobRunDTO,
    request: Request,
    use_case=Depends(update_integration_job_run_use_case),

) -> UpdateIntegrationJobRunResponseDTO:
    """
    Update an integration job run.

    - **job_id**: Job run ID
    - **job_name**: Updated job name
    - **description**: Updated job description
    - **config**: Updated job configuration
    - **parameters**: Updated job parameters
    - **priority**: Updated job priority
    - **scheduled_at**: Updated scheduled execution time
    - **timeout_minutes**: Updated timeout in minutes
    """
    try:
        logger.info(
            f"Updating integration job run with ID {job_id}",
            extra={
                "job_id": job_id,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(job_id=job_id, dto=payload, current_user=current_user)

        logger.info(
            f"Successfully updated integration job run with ID {job_id}",
            extra={
                "job_id": job_id,
                "job_name": result.job.job_name,
                "user_id": current_user.id,
            }
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error updating integration job run {job_id}: {str(e)}",
            extra={
                "job_id": job_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update integration job run"
        )


@router.post("/{job_id}/cancel", response_model=CancelIntegrationJobRunResponseDTO)
async def cancel_integration_job_run(
    job_id: int,
    reason: Optional[str] = Query(None, description="Reason for cancellation"),
    force_cancel: bool = Query(False, description="Force cancel even if job is running"),
    request: Request = None,
    use_case=Depends(cancel_integration_job_run_use_case),

) -> CancelIntegrationJobRunResponseDTO:
    """
    Cancel an integration job run.

    - **job_id**: Job run ID
    - **reason**: Reason for cancellation
    - **force_cancel**: Force cancel even if job is running
    """
    try:
        dto = CancelIntegrationJobRunDTO(
            job_id=job_id,
            reason=reason,
            force_cancel=force_cancel,
        )

        logger.info(
            f"Canceling integration job run with ID {job_id}",
            extra={
                "job_id": job_id,
                "force_cancel": force_cancel,
                "reason": reason,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(dto=dto, current_user=current_user)

        logger.info(
            f"Successfully canceled integration job run with ID {job_id}",
            extra={
                "job_id": job_id,
                "user_id": current_user.id,
            }
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error canceling integration job run {job_id}: {str(e)}",
            extra={
                "job_id": job_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel integration job run"
        )


@router.post("/{job_id}/retry", response_model=RetryIntegrationJobRunResponseDTO)
async def retry_integration_job_run(
    job_id: int,
    retry_config: Optional[Dict[str, Any]] = None,
    reset_parameters: bool = Query(False, description="Reset job parameters for retry"),
    request: Request = None,
    use_case=Depends(retry_integration_job_run_use_case),

) -> RetryIntegrationJobRunResponseDTO:
    """
    Retry an integration job run.

    - **job_id**: Job run ID
    - **retry_config**: Override configuration for retry
    - **reset_parameters**: Reset job parameters for retry
    """
    try:
        dto = RetryIntegrationJobRunDTO(
            job_id=job_id,
            retry_config=retry_config or {},
            reset_parameters=reset_parameters,
        )

        logger.info(
            f"Retrying integration job run with ID {job_id}",
            extra={
                "job_id": job_id,
                "reset_parameters": reset_parameters,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(dto=dto, current_user=current_user)

        logger.info(
            f"Successfully retried integration job run with ID {job_id}",
            extra={
                "original_job_id": job_id,
                "retry_job_id": result.retry_job.id,
                "user_id": current_user.id,
            }
        )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error retrying integration job run {job_id}: {str(e)}",
            extra={
                "job_id": job_id,
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retry integration job run"
        )


@router.get("/stats/summary", response_model=IntegrationJobRunStatsResponseDTO)
async def get_integration_job_run_stats(
    integration_id: Optional[int] = Query(None, description="Filter by integration ID"),
    status: Optional[str] = Query(None, description="Filter by job status"),
    job_type: Optional[str] = Query(None, description="Filter by job type"),
    start_date: Optional[datetime] = Query(None, description="Filter jobs after this date"),
    end_date: Optional[datetime] = Query(None, description="Filter jobs before this date"),
    organization_id: Optional[int] = Query(None, description="Filter by organization ID"),
    request: Request = None,
    use_case=Depends(get_integration_job_run_stats_use_case),

) -> IntegrationJobRunStatsResponseDTO:
    """
    Get integration job runs statistics.

    - **integration_id**: Filter by integration ID
    - **status**: Filter by job status
    - **job_type**: Filter by job type
    - **start_date**: Filter jobs after this date
    - **end_date**: Filter jobs before this date
    - **organization_id**: Filter by organization ID
    """
    try:
        logger.info(
            "Retrieving integration job runs statistics",
            extra={
                "integration_id": integration_id,
                "status": status,
                "job_type": job_type,
                "organization_id": organization_id,
                "user_id": current_user.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(
            integration_id=integration_id,
            status=status,
            job_type=job_type,
            start_date=start_date,
            end_date=end_date,
            organization_id=organization_id,
            current_user=current_user
        )

        logger.info(
            "Successfully retrieved integration job runs statistics",
            extra={
                "total_jobs": result.total_jobs,
                "success_rate": result.success_rate,
                "user_id": current_user.id,
            }
        )

        return result

    except Exception as e:
        logger.error(
            f"Error retrieving integration job runs statistics: {str(e)}",
            extra={
                "user_id": current_user.id,
                "error": str(e),
            },
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve integration job runs statistics"
        )
