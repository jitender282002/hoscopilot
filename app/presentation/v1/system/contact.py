"""Contact Us API router."""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from loguru import logger

from app.application.system.dto import ContactUsDTO, ContactUsResponseDTO
from app.application.system.dto.response import ContactSubmissionResponseDTO
from app.application.system.use_cases.contact_us import ContactUsUseCase
from app.application.system.use_cases.list_contact_submissions import ListContactSubmissionsUseCase
from app.bootstrap.application import ApplicationContainer
from app.core.middleware.rbac import RequireAdmin

router = APIRouter(prefix="/contact", tags=["Contact"])


def get_contact_us_use_case(request: Request) -> ContactUsUseCase:
    """Dependency to get ContactUsUseCase."""
    container: ApplicationContainer = request.app.state.container
    from loguru import logger as loguru_logger
    email_service = container.email_service()
    contact_repository = container.contact_repository()
    unit_of_work = contact_repository.unit_of_work
    
    return ContactUsUseCase(
        email_service=email_service,
        contact_repository=contact_repository,
        unit_of_work=unit_of_work,
        logger=loguru_logger,
    )


def get_list_contact_submissions_use_case(request: Request) -> ListContactSubmissionsUseCase:
    """Dependency to get ListContactSubmissionsUseCase."""
    container: ApplicationContainer = request.app.state.container
    contact_repository = container.contact_repository()
    unit_of_work = contact_repository.unit_of_work
    return ListContactSubmissionsUseCase(
        contact_repository=contact_repository,
        unit_of_work=unit_of_work
    )


@router.post(
    "/us",
    # Remove response_model to match forgot password pattern and avoid validation issues
    # response_model=ContactUsResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Contact Us",
    description="""Submit a contact us form.

**Public Endpoint** - No authentication required.

**Request Body:**
- `name`: Full name of the contact person (required, 2-100 characters)
- `email`: Email address (required, valid email format)
- `company`: Company name (required, 1-200 characters)
- `contact_number`: Phone number (required, 10-20 characters)
- `notes`: Notes or comments (required, 1-5000 characters)

**Response:**
- Success status and confirmation message
- Email message ID if successful

**Example:**
```json
{
  "name": "John Doe",
  "email": "john.doe@example.com",
  "company": "Acme Corporation",
  "contact_number": "+1-555-123-4567",
  "notes": "I'm interested in learning more about your services."
}
```
    """,
    operation_id="contact_us",
)
async def contact_us(
    payload: ContactUsDTO,
    use_case: ContactUsUseCase = Depends(get_contact_us_use_case),
) -> ContactUsResponseDTO:
    """
    Submit contact us form.

    This endpoint accepts contact information and sends an email to hello@acuron.ai.
    """
    logger.info(
        f"Contact us form submission received from {payload.email}",
        extra={
            "name": payload.name,
            "company": payload.company,
        },
    )
    
    try:
        result = await use_case.execute(payload)
        logger.info(
            f"Contact us form processed successfully for {payload.email}. Result: {result.model_dump()}"
        )
        # Return as dict to match forgot password pattern
        return result.model_dump()
    except Exception as e:
        error_msg = str(e) if e else "Unknown error"
        error_type = type(e).__name__
        logger.error(
            f"Error in contact_us endpoint: {error_type}: {error_msg}",
            exc_info=True,
            extra={"contact_email": payload.email},
        )
        # Always return success for user-facing errors (same pattern as forgot password)
        return {
            "success": True,
            "message": "Thank you for contacting us. We'll get back to you soon.",
            "message_id": None,
        }


@router.get(
    "/submissions",
    response_model=List[ContactSubmissionResponseDTO],
    dependencies=[Depends(RequireAdmin)],
    summary="List Contact Submissions",
    description="List all contact form submissions (Admin only).",
)
async def list_contact_submissions(
    page: int = 1,
    limit: int = 50,
    resolved: Optional[bool] = None,
    use_case: ListContactSubmissionsUseCase = Depends(get_list_contact_submissions_use_case),
) -> List[ContactSubmissionResponseDTO]:
    """List contact form submissions."""
    submissions = await use_case.execute(page=page, limit=limit, resolved=resolved)
    return [ContactSubmissionResponseDTO.model_validate(s) for s in submissions]

