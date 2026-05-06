"""Export History API Router."""

from fastapi import APIRouter

router = APIRouter(
    prefix="/export-history",
    tags=[" Export History"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
    },
)

# TODO: Add export history endpoints here
# Example:
# @router.get("/", response_model=List[ExportHistoryResponseDTO])
# async def list_export_history(...)
