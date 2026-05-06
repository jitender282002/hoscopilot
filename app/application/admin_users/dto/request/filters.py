from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.domain.enums import AdminRoleEnum


class AdminUserFilters(BaseModel):
    id: Optional[int] = None
    name: Optional[str] = None
    email: Optional[str] = None
    username: Optional[str] = None
    role: Optional[AdminRoleEnum] = None
    is_active: Optional[bool] = None
    search: Optional[str] = None
    created_after: Optional[datetime] = None
    include_inactive: Optional[bool] = None
