from datetime import datetime
from enum import Enum
from typing import Optional, List

from pydantic import BaseModel, Field, field_validator

from app.domain.enums import OrgUserRoleEnum, OrgUserPermissionEnum, OrgUserStatusEnum


class SortField(str, Enum):
    """Available fields for sorting org users."""

    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    NAME = "name"
    EMAIL = "email"
    USERNAME = "username"
    ROLE = "role"
    STATUS = "status"


class SortOrder(str, Enum):
    """Available sort orders."""

    ASC = "asc"
    DESC = "desc"


# noinspection PyMethodParameters
class ListOrgUserDTO(BaseModel):
    """DTO for listing and filtering org users."""

    page: int = Field(default=1, ge=1, description="Page number (1-based)")
    page_size: int = Field(
        default=20, ge=1, le=200, description="Number of items per page (1-200)"
    )
    search: Optional[str] = Field(
        None,
        min_length=2,
        max_length=100,
        description="Search term to filter users by name, email, or username",
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    role: Optional[OrgUserRoleEnum] = Field(None, description="Filter by user role")
    status: Optional[OrgUserStatusEnum] = Field(
        None, description="Filter by user status"
    )
    permissions: Optional[List[OrgUserPermissionEnum]] = Field(
        None, description="Filter by user permissions"
    )
    is_active: Optional[bool] = Field(
        None, description="Filter by active/inactive status"
    )
    created_after: Optional[datetime] = Field(
        None, description="Filter users created after this datetime"
    )
    sort_by: Optional[SortField] = Field(
        default=SortField.CREATED_AT, description="Field to sort by"
    )
    sort_order: Optional[SortOrder] = Field(
        default=SortOrder.DESC, description="Sort order (asc/desc)"
    )
    include_inactive: bool = Field(
        default=False, description="Include inactive users in results"
    )

    @field_validator("search")
    def validate_search(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) < 2:
                raise ValueError("Search term must be at least 2 characters")
        return v
