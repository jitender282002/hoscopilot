from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator
from pydantic_core.core_schema import ValidationInfo

from app.core.validation.password import (
    validate_password_strength,
    PasswordValidationError,
)
from app.domain.enums import AdminRoleEnum


class CreateAdminDTO(BaseModel):
    """DTO for creating a new admin user."""

    name: Optional[str] = Field(
        None,
        min_length=2,
        max_length=100,
        description="Full name of the admin user (defaults to username if not provided)",
    )
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Unique username (1-50 chars, any string allowed)",
    )
    email: EmailStr = Field(..., description="Email address of the admin user")
    password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="Password (min 8 chars, 1 uppercase, 1 lowercase, 1 number, 1 special character)",
    )
    role: AdminRoleEnum = Field(
        default=AdminRoleEnum.ADMIN,
        description="Role of the admin user (defaults to admin_users)",
    )
    is_active: bool = Field(
        default=True, description="Whether the admin account is active"
    )

    # ---------------- Password Validation ---------------- #

    @field_validator("password")
    def validate_password(cls, value: str) -> str:
        """Validate password strength."""
        try:
            return validate_password_strength(value)
        except PasswordValidationError as e:
            raise ValueError(str(e))

    # ---------------- Auto-fill `name` from username ---------------- #

    @field_validator("name")
    def set_name_from_username(
        cls, value: Optional[str], info: ValidationInfo
    ) -> Optional[str]:
        """Use username as name if name is blank or None."""
        if not value or not value.strip():
            username = info.data.get("username")
            return username  # auto fill
        return value.strip()


class BulkCreateUsersDTO(BaseModel):
    """DTO for bulk creating multiple admin users."""

    users: List[CreateAdminDTO] = Field(
        ..., min_length=1, max_length=100, description="List of admin users to create"
    )
