from enum import Enum
from typing import Any, Dict, Generic, List, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar('T')

class ResponseStatus(str, Enum):
    SUCCESS = "success"
    ERROR = "error"
    PARTIAL = "partial"

class PaginationMeta(BaseModel):
    total: int
    page: int
    size: int
    total_pages: int

class BaseResponse(BaseModel, Generic[T]):
    status: ResponseStatus
    message: str
    data: Optional[T] = None
    meta: Optional[Dict[str, Any]] = None

class SuccessResponse(BaseResponse[T]):
    status: ResponseStatus = ResponseStatus.SUCCESS

class ErrorResponse(BaseResponse[None]):
    status: ResponseStatus = ResponseStatus.ERROR
    code: str
    details: Optional[Dict[str, Any]] = None

class PaginatedResponse(BaseResponse[List[T]]):
    status: ResponseStatus = ResponseStatus.SUCCESS
    pagination: PaginationMeta
