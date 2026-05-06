from typing import Optional

from pydantic import BaseModel, Field, field_validator, EmailStr, model_validator

from app.core.validation.password import (
    validate_password_strength,
    PasswordValidationError,
)
from app.domain.enums import AdminRoleEnum


# noinspection PyMethodParameters
class LoginAdminDTO(BaseModel):
    """DTO for admin user login.

    The identifier can be either an email address or username.
    The system will automatically detect the format and handle it accordingly.
    """

    identifier: str = Field(
        ...,
        min_length=3,
        max_length=255,
        description="Email address or username for login",
    )
    password: str = Field(
        ..., min_length=8, max_length=100, description="Password (min 8 chars)"
    )
    fingerprint: Optional[str] = Field(
        None,
        max_length=500,
        description="Client-side device fingerprint for security tracking",
    )


# noinspection PyMethodParameters
class ChangePasswordDTO(BaseModel):
    """DTO for changing user password."""

    current_password: str = Field(..., min_length=8, description="Current password")
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="New password (min 8 chars, 1 uppercase, 1 lowercase, 1 number, 1 special character)",
    )
    confirm_password: str = Field(
        ..., min_length=8, max_length=100, description="Confirm new password"
    )

    @field_validator("new_password")
    def validate_password_strength(cls, v):
        try:
            return validate_password_strength(v)
        except PasswordValidationError as e:
            raise ValueError(str(e))

    @model_validator(mode="after")
    def passwords_match(self):
        """Validate that confirm_password matches new_password."""
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class ChangeRoleDTO(BaseModel):
    """DTO for changing user role."""

    role: AdminRoleEnum = Field(..., description="New role for the user")
    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for role change (audit log)"
    )


class ActivateUserDTO(BaseModel):
    """DTO for activating user account."""

    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for activation (audit log)"
    )


class DeactivateUserDTO(BaseModel):
    """DTO for deactivating user account."""

    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for deactivation (audit log)"
    )


class PermanentlyDeleteUserDTO(BaseModel):
    """DTO for permanently deleting user account."""

    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for permanent deletion (audit log)"
    )
    force: bool = Field(
        False,
        description="Force deletion even if it's the last superadmin (superadmin only)",
    )


class RevokeAllSessionsDTO(BaseModel):
    """DTO for revoking all user sessions."""

    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for session revocation (audit log)"
    )
    revoke_refresh_tokens: bool = Field(
        True, description="Whether to also revoke refresh tokens"
    )
    include_current_session: bool = Field(
        True, description="Whether to include the current session in revocation"
    )


class GeneratePasswordResetLinkDTO(BaseModel):
    """DTO for generating password reset link."""

    reset_base_url: Optional[str] = Field(
        None,
        description="(Deprecated) Base URL for the password reset page - now uses FRONTEND_URL from settings",
        deprecated=True,
    )
    reason: Optional[str] = Field(
        None,
        max_length=500,
        description="Reason for password reset request (audit log)",
    )


class SendOrgUserPasswordResetDTO(BaseModel):
    """DTO for super admin to send password reset invitation to org users."""

    email: EmailStr = Field(..., description="Email address of the org user")
    organization_id: Optional[int] = Field(
        None, description="Optional organization ID to filter users"
    )


class RequestPasswordResetDTO(BaseModel):
    """DTO for requesting a password reset."""

    email: EmailStr = Field(..., description="Email address for password reset")
    recaptcha_token: Optional[str] = Field(
        None, description="reCAPTCHA token for rate limiting"
    )
    ip_address: Optional[str] = Field(
        None, description="IP address of the client making the request"
    )
    user_agent: Optional[str] = Field(
        None, description="User agent of the client making the request"
    )


# noinspection PyMethodParameters
class ResetPasswordDTO(BaseModel):
    """DTO for resetting password with a token."""

    token: str = Field(
        ...,
        min_length=32,
        max_length=4096,
        description="Password reset token (UUID or JWT)",
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="New password (min 8 chars, 1 uppercase, 1 lowercase, 1 number, 1 special character)",
    )
    confirm_password: str = Field(
        ..., min_length=8, max_length=100, description="Confirm new password"
    )
    ip_address: Optional[str] = Field(
        None, description="IP address of the client making the request"
    )
    user_agent: Optional[str] = Field(
        None, description="User agent of the client making the request"
    )

    @field_validator("new_password")
    def validate_password_strength(cls, v):
        try:
            return validate_password_strength(v)
        except PasswordValidationError as e:
            raise ValueError(str(e))

    @model_validator(mode="after")
    def passwords_match(self):
        """Validate that confirm_password matches new_password."""
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self
