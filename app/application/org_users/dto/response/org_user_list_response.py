from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field, ConfigDict

from app.application.org_users.dto.response.org_user_response import OrgUserResponseDTO


class PaginationMetadata(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., ge=0, description="Total number of items across all pages")
    page: int = Field(..., ge=1, description="Current page number (1-based)")
    page_size: int = Field(..., ge=1, le=200, description="Number of items per page")
    total_pages: int = Field(..., ge=0, description="Total number of pages")
    has_next: bool = Field(..., description="Whether there are more pages available")
    has_previous: bool = Field(
        ..., description="Whether there are previous pages available"
    )

    model_config = ConfigDict(from_attributes=True)


class OrgUserListResponseDTO(BaseModel):
    """Paginated response DTO for org user lists.

    This DTO provides a consistent structure for paginated lists of org users,
    including metadata about the pagination and the list of items.
    """

    items: List[OrgUserResponseDTO] = Field(
        ..., description="List of org users in the current page"
    )

    meta: PaginationMetadata = Field(..., description="Pagination metadata")

    # For backward compatibility
    @property
    def total(self) -> int:
        return self.meta.total

    @property
    def page(self) -> int:
        return self.meta.page

    @property
    def page_size(self) -> int:
        return self.meta.page_size

    @property
    def total_pages(self) -> int:
        return self.meta.total_pages

    @property
    def has_next(self) -> bool:
        return self.meta.has_next

    @property
    def has_previous(self) -> bool:
        return self.meta.has_previous

    model_config = ConfigDict(from_attributes=True)
