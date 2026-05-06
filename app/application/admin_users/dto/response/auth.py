from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    """Base token response model containing access and refresh tokens.

    This DTO ensures clean serialization of token data by explicitly defining all fields
    and providing consistent output formatting.
    """

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="Bearer", description="Type of the token")
    expires_in: int = Field(..., description="Access token expiration time in seconds")

    def model_dump(self, **kwargs):
        """Custom model dump to ensure clean serialization without duplicates."""
        data = super().model_dump(**kwargs)
        # Ensure consistent field ordering
        return {
            k: data[k]
            for k in ["access_token", "refresh_token", "token_type", "expires_in"]
            if k in data
        }


class AdminLoginResponseDTO(TokenResponse):
    """Response returned after successful admin login.

    This DTO extends TokenResponse with user-specific fields and ensures
    consistent serialization of all fields.
    """

    id: int = Field(..., description="Admin user ID")
    email: str = Field(..., description="Admin email address")
    name: Optional[str] = Field(None, description="Full name of the admin")
    username: str = Field(..., description="Username of the admin")
    role: str = Field(..., description="Role from AdminRoleEnum")
    last_login_at: Optional[datetime] = Field(
        None,
        description="Timestamp of previous successful login",
    )
    device: Optional[dict] = Field(
        None, description="Device information from user agent parsing"
    )
    fingerprint: Optional[str] = Field(
        None, description="Client-side device fingerprint"
    )

    def model_dump(self, **kwargs):
        """Custom model dump to ensure clean serialization without duplicates."""
        data = super().model_dump(**kwargs)
        # Ensure consistent field ordering and handle None values
        field_order = [
            "id",
            "email",
            "username",
            "name",
            "role",
            "last_login_at",
            "device",
            "fingerprint",
            "access_token",
            "refresh_token",
            "token_type",
            "expires_in",
        ]
        return {k: data.get(k) for k in field_order if k in data}


class PermanentDeleteResponseDTO(BaseModel):
    """Response returned after permanently deleting an admin user.

    This DTO provides a consistent response format for delete operations,
    including status and a descriptive message.
    """

    status: str = Field(..., description="Operation status (e.g., 'success', 'error')")
    message: str = Field(..., description="Detailed message about the operation")

    def model_dump(self, **kwargs):
        """Ensure consistent field ordering in the output."""
        data = super().model_dump(**kwargs)
        return {"status": data["status"], "message": data["message"]}
