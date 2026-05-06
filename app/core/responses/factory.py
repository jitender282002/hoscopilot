from typing import Any, Dict, List, Optional, TypeVar

from fastapi import status
from fastapi.responses import JSONResponse

from app.core.schemas.error import ErrorResponse, ErrorDetail
from .models import (
    SuccessResponse,
    PaginatedResponse, PaginationMeta
)

T = TypeVar('T')


class ResponseBuilder:
    """Builder pattern for constructing responses (DRY principle)."""

    def __init__(self, status_code: int = status.HTTP_200_OK):
        self.status_code = status_code
        self.headers: Dict[str, str] = {}
        self.meta: Optional[Dict[str, Any]] = None

    def with_headers(self, headers: Optional[Dict[str, str]]) -> "ResponseBuilder":
        """Add custom headers."""
        if headers:
            self.headers.update(headers)
        return self

    def with_meta(self, meta: Optional[Dict[str, Any]]) -> "ResponseBuilder":
        """Add metadata."""
        if meta:
            self.meta = meta
        return self

    def with_status(self, status_code: int) -> "ResponseBuilder":
        """Set status code."""
        self.status_code = status_code
        return self

    def build_json_response(self, content: Dict[str, Any]) -> JSONResponse:
        """Build JSONResponse with configured headers and status."""
        return JSONResponse(
            content=content,
            status_code=self.status_code,
            headers=self.headers
        )


class ResponseFactory:
    """Factory for creating standardized API responses."""

    @staticmethod
    def success(
        data: Any = None,
        message: str = "Operation completed successfully",
        status_code: int = status.HTTP_200_OK,
        headers: Optional[Dict[str, str]] = None,
        meta: Optional[Dict[str, Any]] = None
    ) -> JSONResponse:
        response = SuccessResponse(
            message=message,
            data=data,
            meta=meta
        )
        return (ResponseBuilder(status_code)
                .with_headers(headers)
                .with_meta(meta)
                .build_json_response(response.model_dump(exclude_none=True)))

    @classmethod
    def paginated(
        cls,
        items: List[Any],
        total: int,
        page: int,
        size: int,
        message: str = "Data retrieved successfully",
        status_code: int = status.HTTP_200_OK,
        headers: Optional[Dict[str, str]] = None,
        meta: Optional[Dict[str, Any]] = None
    ) -> JSONResponse:
        total_pages = (total + size - 1) // size if size > 0 else 1
        pagination = PaginationMeta(
            total=total,
            page=page,
            size=size,
            total_pages=total_pages
        )

        response = PaginatedResponse(
            message=message,
            data=items,
            pagination=pagination,
            meta=meta
        )

        return (ResponseBuilder(status_code)
                .with_headers(headers)
                .with_meta(meta)
                .build_json_response(response.model_dump(exclude_none=True)))

    @classmethod
    def error(
        cls,
        message: str,
        code: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> JSONResponse:
        """Create a standardized error response."""
        error_detail = ErrorDetail(
            code=code,
            message=message,
            details=details
        )
        response = ErrorResponse(error=error_detail)

        return (ResponseBuilder(status_code)
                .with_headers(headers)
                .build_json_response(response.model_dump(exclude_none=True)))
