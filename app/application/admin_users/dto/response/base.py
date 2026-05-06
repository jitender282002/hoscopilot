from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.domain.enums import AdminRoleEnum


from app.application.base.dto.response import MaskableResponseDTO


class AdminBaseDTO(MaskableResponseDTO):
    """Base DTO for admin user responses."""

    id: int = Field(..., description="Unique identifier for the admin user")
    name: Optional[str] = Field(None, description="Full name of the admin user")
    email: str = Field(..., description="Email address", json_schema_extra={"mask": "email"})
    username: str = Field(..., description="Unique username", json_schema_extra={"mask": "username"})
    role: AdminRoleEnum = Field(..., description="User role")
    is_active: bool = Field(..., description="Whether the account is active")
    created_at: datetime = Field(..., description="Account creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    last_login_at: Optional[datetime] = Field(
        None, description="Timestamp of last successful login"
    )
