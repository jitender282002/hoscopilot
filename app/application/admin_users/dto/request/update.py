from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# noinspection PyMethodParameters
class UpdateAdminDTO(BaseModel):
    """DTO for updating an existing admin user."""

    name: Optional[str] = Field(
        None, min_length=2, max_length=100, description="Full name of the admin user"
    )
    username: Optional[str] = Field(
        None,
        min_length=3,
        max_length=50,
        description="Unique username (1-50 chars, any string allowed)",
    )
    email: Optional[EmailStr] = Field(
        None, description="Email address of the admin user"
    )

    @field_validator("username")
    def validate_username(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError("Username cannot be empty")
        return v
