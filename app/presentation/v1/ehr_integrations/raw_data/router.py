"""EHR Raw Data API Router."""

from fastapi import APIRouter

router = APIRouter(
    prefix="/ehr-raw-data",
    tags=[" EHR Integrations"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
    },
)

# TODO: Add EHR raw data endpoints here
# Example:
# @router.get("/", response_model=List[EHRRawDataResponseDTO])
# async def list_ehr_raw_data(...)
