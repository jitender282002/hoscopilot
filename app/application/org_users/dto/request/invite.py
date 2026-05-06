from __future__ import annotations

from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.domain.enums import OrgUserPermissionEnum, OrgUserRoleEnum


class CreateInvitationDTO(BaseModel):
    """DTO for creating an organization invitation."""

    email: EmailStr = Field(..., description="Email address to invite")
    role: OrgUserRoleEnum = Field(
        OrgUserRoleEnum.USER, description="Role to assign (e.g., 'USER', 'ADMIN')"
    )
    permissions: Optional[List[OrgUserPermissionEnum]] = Field(
        default_factory=list, description="Permissions to grant"
    )
    message: Optional[str] = Field(
        None, max_length=500, description="Personal message for the invitee"
    )
    expires_in_hours: Optional[int] = Field(
        48, ge=1, le=168, description="Invitation expiration in hours (max 7 days)"
    )


class VerifyInvitationDTO(BaseModel):
    """DTO for verifying an invitation token."""

    token: str = Field(
        ..., min_length=32, max_length=64, description="Invitation token"
    )


class AcceptInvitationDTO(BaseModel):
    """DTO for accepting an invitation and creating user account."""

    token: str = Field(
        ..., min_length=32, max_length=64, description="Invitation token"
    )
    name: str = Field(..., min_length=1, max_length=128, description="Full name")
    username: str = Field(..., min_length=3, max_length=50, description="Username")
    password: str = Field(..., min_length=8, max_length=100, description="Password")
    confirm_password: str = Field(..., description="Confirm password")

    @field_validator("password")
    def validate_password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one number")
        return v

    @field_validator("username")
    def validate_username(cls, v):
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError(
                "Username can only contain letters, numbers, hyphens, and underscores"
            )
        return v.lower()

    def model_dump(self, **kwargs):
        data = super().model_dump(**kwargs)
        # Remove confirm_password before returning
        data.pop("confirm_password", None)
        return data
