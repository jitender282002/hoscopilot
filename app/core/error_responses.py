from typing import Any, Dict, Optional

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    message: str
    code: str
    status: int
    details: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    error: ErrorDetail

    @classmethod
    def create(
        cls,
        message: str,
        code: str,
        status_code: int,
        details: Optional[Dict[str, Any]] = None,
    ) -> "ErrorResponse":
        return cls(
            error=ErrorDetail(
                message=message, code=code, status=status_code, details=details
            )
        )


# Common error responses
ADMIN_ALREADY_EXISTS = ErrorResponse.create(
    message="An account with this email already exists",
    code="ADMIN_ALREADY_EXISTS",
    status_code=409,
)

ADMIN_NOT_FOUND = ErrorResponse.create(
    message="The requested admin user could not be found",
    code="ADMIN_NOT_FOUND",
    status_code=404,
)

INVALID_CREDENTIALS = ErrorResponse.create(
    message="Invalid email or password", code="INVALID_CREDENTIALS", status_code=401
)

PERMISSION_DENIED = ErrorResponse.create(
    message="You don't have permission to perform this action",
    code="PERMISSION_DENIED",
    status_code=403,
)

INVALID_PASSWORD = ErrorResponse.create(
    message="Password does not meet the requirements",
    code="INVALID_PASSWORD_FORMAT",
    status_code=400,
    details={
        "requirements": [
            "Minimum 8 characters",
            "At least one uppercase letter",
            "At least one lowercase letter",
            "At least one number",
            "At least one special character",
        ]
    },
)


def create_error_response(
    message: str, code: str, status_code: int, details: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Helper function to create a consistent error response."""
    return ErrorResponse.create(
        message=message, code=code, status_code=status_code, details=details
    ).model_dump()
