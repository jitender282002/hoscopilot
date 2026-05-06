from __future__ import annotations

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator

from app.domain.enums import OrgUserRoleEnum, OrgUserStatusEnum


from app.application.base.dto.response import MaskableResponseDTO


class PasswordResetResponseDTO(BaseModel):
    """Response DTO for password reset request."""

    success: bool = Field(..., description="Whether the request was processed successfully")
    message: str = Field(..., description="Information message about the request status")
    email: EmailStr = Field(..., description="Email address the reset link was sent to")
    timestamp: datetime = Field(..., description="Timestamp of the request")

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={datetime: lambda v: v.isoformat() if v else None},
    )


class ChangePasswordResponseDTO(BaseModel):
    """Response DTO for password change operations."""

    success: bool = Field(..., description="Whether the password change was successful")
    message: str = Field(..., description="Success or error message")
    user_id: int = Field(..., description="ID of the user whose password was changed")
    timestamp: datetime = Field(..., description="Timestamp of the password change")

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={datetime: lambda v: v.isoformat() if v else None},
    )


class OrgUserResponseDTO(MaskableResponseDTO):
    """Response DTO for org user data.

    This DTO is used for all org user responses to ensure consistent
    data structure and security by controlling which fields are exposed.
    """

    id: int = Field(..., description="Unique identifier for the org user")
    name: Optional[str] = Field(
        None, min_length=2, max_length=100, description="Full name of the org user"
    )
    email: EmailStr = Field(..., description="Email address (must be valid)", json_schema_extra={"mask": "email"})
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_\-\.]+$",
        description="Unique username (3-50 chars, alphanumeric with ._-)",
        json_schema_extra={"mask": "username"},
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

    @field_validator("email", mode="before")
    @classmethod
    def convert_email_to_string(cls, v):
        """Convert Email value object to string."""
        if hasattr(v, "value"):
            return v.value
        return str(v)

    @field_validator("username", mode="before")
    @classmethod
    def convert_username_to_string(cls, v):
        """Convert Username value object to string."""
        if hasattr(v, "value"):
            return v.value
        return str(v)

    @field_validator("permissions", mode="before")
    @classmethod
    def convert_permissions_to_strings(cls, v):
        """Convert permission enums to strings for JSON serialization."""
        if v is None:
            return []
        if isinstance(v, list):
            return [perm.value if hasattr(perm, "value") else str(perm) for perm in v]
        return v

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={datetime: lambda v: v.isoformat() if v else None},
    )


class OrgUserInviteResponseDTO(MaskableResponseDTO):
    """Response DTO for org user invitation."""

    id: int = Field(..., description="Unique identifier for the org user")
    email: EmailStr = Field(..., description="Email address of the invited user", json_schema_extra={"mask": "email"})
    username: str = Field(..., description="Username of the invited user", json_schema_extra={"mask": "username"})
    role: OrgUserRoleEnum = Field(..., description="Assigned role")
    permissions: List[str] = Field(
        default_factory=list, description="Assigned permissions"
    )
    status: OrgUserStatusEnum = Field(..., description="Invitation status")
    organization_id: int = Field(..., description="Organization ID")
    created_at: datetime = Field(..., description="Invitation creation timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={datetime: lambda v: v.isoformat() if v else None},
    )
