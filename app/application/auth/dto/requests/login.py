"""Login request DTOs."""
from pydantic import BaseModel, Field


class LoginRequestDTO(BaseModel):
    """Request model for user login.

    This model accepts either an email or username along with a password.
    """

    identifier: str = Field(
        ...,
        description="User's email address or username",
        example="user@example.com or johndoe",
        min_length=3,
        max_length=255,
    )
    password: str = Field(
        ...,
        description="User's password",
        example="securepassword123",
        min_length=8,
        max_length=128,
    )


class TokenRefreshRequestDTO(BaseModel):
    """Request model for token refresh."""

    refresh_token: str = Field(
        ...,
        description="Refresh token to get a new access token",
        example="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    )
