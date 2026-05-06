from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, ConfigDict

from app.domain.enums import OrgUserRoleEnum, OrgUserPermissionEnum, OrgUserStatusEnum


class OrgUserFilters(BaseModel):
    id: Optional[int] = None
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    username: Optional[str] = None
    role: Optional[OrgUserRoleEnum] = None
    permissions: Optional[List[OrgUserPermissionEnum]] = None
    status: Optional[OrgUserStatusEnum] = None
    is_active: Optional[bool] = None
    organization_id: Optional[int] = None
    search: Optional[str] = None
    created_after: Optional[datetime] = None
    include_inactive: Optional[bool] = None

    model_config = ConfigDict(from_attributes=True)
