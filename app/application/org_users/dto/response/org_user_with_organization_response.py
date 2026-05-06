from __future__ import annotations

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field, ConfigDict, EmailStr

from app.domain.enums import OrgUserRoleEnum, OrgUserStatusEnum, OrganizationStatusEnum


class OrganizationInfoDTO(BaseModel):
    """Organization information included in user profile response."""

    id: int = Field(..., description="Organization ID")
    name: str = Field(..., description="Company name")
    customer_id: Optional[str] = Field(None, description="Customer ID (external reference)")
    number_of_employees: int = Field(0, description="Number of employees (user count)")
    ehr_status: Optional[str] = Field(None, description="EHR integration status (active/inactive)")
    status: OrganizationStatusEnum = Field(..., description="Organization status")
    is_active: bool = Field(..., description="Whether the organization is active")

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={datetime: lambda v: v.isoformat() if v else None},
    )


class OrgUserWithOrganizationResponseDTO(BaseModel):
    """Response DTO for org user profile with organization information."""

    # User fields
    id: int = Field(..., description="Unique identifier for the org user")
    name: Optional[str] = Field(
        None, min_length=2, max_length=100, description="Full name of the org user"
    )
    email: EmailStr = Field(..., description="Email address (must be valid)")
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_\-\.]+$",
        description="Unique username (3-50 chars, alphanumeric with ._-)",
    )
    role: OrgUserRoleEnum = Field(..., description="User role within the organization")
    permissions: List[str] = Field(default_factory=list, description="User permissions")
    status: OrgUserStatusEnum = Field(..., description="User account status")
    is_active: bool = Field(..., description="Whether the user account is active")
    organization_id: int = Field(..., description="Organization ID")
    created_at: datetime = Field(..., description="Account creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    last_login_at: Optional[datetime] = Field(
        None, description="Timestamp of last successful login"
    )
    profile_photo_url: Optional[str] = Field(
        None, description="URL to the user's profile photo"
    )

    # Organization fields
    organization: Optional[OrganizationInfoDTO] = Field(
        None, description="Organization information"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={datetime: lambda v: v.isoformat() if v else None},
    )

