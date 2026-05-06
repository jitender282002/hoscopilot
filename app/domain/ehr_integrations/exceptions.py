from typing import Optional

from fastapi import status

from app.core.exceptions import AppException


class EHRDomainError(AppException):
    """Base class for EHR domain errors."""
    code = "ehr_domain_error"
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    def __init__(
        self,
        detail: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        code: Optional[str] = None,
        **meta
    ):
        self.code = code or self.code
        self.status_code = status_code
        super().__init__(status_code=self.status_code, detail=detail, code=self.code, meta=meta)

class EHRValidationError(EHRDomainError):
    """Raised when EHR integration data is invalid."""
    code = "ehr_validation_error"
    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(self, detail: str, **meta):
        super().__init__(detail=detail, status_code=self.status_code, **meta)

class EHRIntegrationNameRequiredError(EHRValidationError):
    """Raised when integration name is missing."""
    code = "integration_name_required"

    def __init__(self):
        super().__init__("Integration name is required")
