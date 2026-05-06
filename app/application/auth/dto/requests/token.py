"""Token-related request DTOs."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class TokenRefreshRequestDTO(BaseModel):
    """DTO for token refresh request."""

    refresh_token: str = Field(..., description="Refresh token")


class TokenRevokeRequestDTO(BaseModel):
    """DTO for token revocation request."""

    token: str = Field(..., description="Token to revoke")


class TokenVerifyRequestDTO(BaseModel):
    """DTO for token verification request."""

    token: str = Field(..., description="Token to verify")


class AdminRevokeTokensRequestDTO(BaseModel):
    """DTO for admin token revocation request."""

    user_id: str = Field(..., description="User ID to revoke tokens for")
    reason: Optional[str] = Field(None, description="Reason for revocation")
