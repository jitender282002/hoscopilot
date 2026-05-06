from typing import Optional, List

from pydantic import BaseModel, Field, EmailStr, ConfigDict

from app.domain.enums import OrgUserRoleEnum, OrgUserPermissionEnum, OrgUserStatusEnum


class UpdateOrgUserRequest(BaseModel):
    name: Optional[str] = Field(
        None, max_length=128, description="Full name of the org user"
    )
    email: Optional[EmailStr] = Field(None, description="Email address")
    username: Optional[str] = Field(
        None, min_length=3, max_length=50, description="Username"
    )
    profile_photo_url: Optional[str] = Field(
        None, max_length=512, description="URL to the user's profile photo"
    )

    model_config = ConfigDict(from_attributes=True)
