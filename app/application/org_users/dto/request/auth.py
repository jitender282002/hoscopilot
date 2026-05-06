from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.validation.password import (
    validate_password_strength,
    PasswordValidationError,
)


class LoginOrgUserDTO(BaseModel):
    """DTO for org user login.

    The identifier can be either an email address or username.
    The system will automatically detect the format and handle it accordingly.
    """

    identifier: str = Field(
        ...,
        min_length=3,
        max_length=255,
        description="Email address or username for login",
    )
    password: str = Field(..., min_length=1, description="Password")
    organization_id: Optional[int] = Field(
        None, description="Organization ID (optional)"
    )
    recaptcha_token: Optional[str] = Field(
        None, description="reCAPTCHA token for rate limiting"
    )


class ChangeOrgUserPasswordDTO(BaseModel):
    """DTO for changing org user password."""

    current_password: str = Field(..., min_length=1, description="Current password")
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
