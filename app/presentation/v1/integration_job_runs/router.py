"""Integration Job Runs API Router."""

from fastapi import APIRouter

router = APIRouter(
    prefix="/integration-job-runs",
    tags=["Integration Job Runs"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
    },
)

# TODO: Add integration job runs endpoints here
# Example:
# @router.get("/", response_model=List[IntegrationJobRunResponseDTO])
# async def list_integration_job_runs(...)
