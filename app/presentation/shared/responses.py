from typing import Generic, TypeVar, Optional, Any
from pydantic import BaseModel

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    status: str = "success"
    message: str = ""
    data: Optional[T] = None


class ErrorResponse(BaseModel):
    status: str = "error"
    message: str = ""
    details: Optional[Any] = None
