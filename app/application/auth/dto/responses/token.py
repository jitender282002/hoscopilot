"""Token-related response DTOs."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TokenResponseDTO(BaseModel):
    """DTO for token response."""

    access_token: str = Field(..., description="Access token")
    refresh_token: str = Field(..., description="Refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiration in seconds")
    expires_at: datetime = Field(..., description="Token expiration timestamp")


class TokenRevocationResponseDTO(BaseModel):
    """DTO for token revocation response."""

    success: bool = Field(..., description="Whether the operation was successful")
    message: str = Field(..., description="Result message")
    revoked_at: datetime = Field(..., description="When the token was revoked")


class TokenVerificationResponseDTO(BaseModel):
    """DTO for token verification response."""

    valid: bool = Field(..., description="Whether the token is valid")
    expires_at: Optional[datetime] = Field(
        None, description="Token expiration timestamp"
    )
    user_id: Optional[str] = Field(
        None, description="User ID associated with the token"
    )
    token_type: Optional[str] = Field(None, description="Type of token")
