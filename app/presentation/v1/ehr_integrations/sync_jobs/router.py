"""EHR Sync Jobs API Router."""

from fastapi import APIRouter

router = APIRouter(
    prefix="/ehr-sync-jobs",
    tags=[" EHR Integrations"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
    },
)

# TODO: Add EHR sync jobs endpoints here
# Example:
# @router.get("/", response_model=List[EHRSyncJobResponseDTO])
# async def list_ehr_sync_jobs(...)
