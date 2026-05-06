from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Core error details structure."""
    code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional structured error context")

class ErrorResponse(BaseModel):
    """Standard API Error Response Wrapper."""
    error: ErrorDetail
