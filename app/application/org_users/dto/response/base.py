from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field, ConfigDict

from app.domain.enums import OrgUserRoleEnum, OrgUserPermissionEnum, OrgUserStatusEnum


class OrgUserBaseDTO(BaseModel):
    """Base DTO for org user responses."""

    id: int = Field(..., description="Unique identifier for the org user")
    name: Optional[str] = Field(None, description="Full name of the org user")
    email: str = Field(..., description="Email address")
    username: str = Field(..., description="Unique username")
    role: OrgUserRoleEnum = Field(..., description="User role")
    permissions: List[OrgUserPermissionEnum] = Field(
        default_factory=list, description="User permissions"
    )
    status: OrgUserStatusEnum = Field(..., description="User status")
    is_active: bool = Field(..., description="Whether the account is active")
    organization_id: int = Field(..., description="Organization ID")
    created_at: datetime = Field(..., description="Account creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    last_login_at: Optional[datetime] = Field(
        None, description="Timestamp of last successful login"
    )
    profile_photo_url: Optional[str] = Field(
        None, description="URL to the user's profile photo"
    )

    model_config = ConfigDict(
        from_attributes=True,
    )
