from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field, ConfigDict

from app.domain.enums import OrgUserRoleEnum, OrgUserPermissionEnum


class CreateOrgUserRequest(BaseModel):
    name: str = Field(..., max_length=128, description="Full name of the org user")
    email: EmailStr = Field(..., description="Email address")
    username: str = Field(..., min_length=3, max_length=50, description="Username")
    password: str = Field(..., min_length=8, description="Password")
    role: OrgUserRoleEnum = Field(default=OrgUserRoleEnum.USER, description="User role")
    permissions: Optional[List[OrgUserPermissionEnum]] = Field(
        default_factory=list, description="User permissions"
    )
    organization_id: int = Field(..., description="Organization ID")

    model_config = ConfigDict(from_attributes=True)
