from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.core.validation.password import (
    validate_password_strength,
    PasswordValidationError,
)


class RequestPasswordResetDTO(BaseModel):
    """DTO for requesting a password reset."""

    email: EmailStr = Field(..., description="Email address for password reset")
    organization_id: Optional[int] = Field(
        None, description="Organization ID to scope the email lookup"
    )
    recaptcha_token: Optional[str] = Field(
        None, description="reCAPTCHA token for rate limiting"
    )
    ip_address: Optional[str] = Field(
        None, description="IP address of the client making the request"
    )
    user_agent: Optional[str] = Field(
        None, description="User agent of the client making the request"
    )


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
