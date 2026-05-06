"""Security module DTOs (Data Transfer Objects).

These objects define the data structures used for input/output of security operations,
ensuring type safety and clear interfaces between layers.
"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class TokenPayload(BaseModel):
    """Payload data for JWT tokens."""

    sub: str = Field(..., description="Subject (usually user ID or email)")
    exp: Optional[datetime] = Field(None, description="Expiration time")
    iat: Optional[datetime] = Field(None, description="Issued at time")
    jti: Optional[str] = Field(None, description="JWT ID")
    scopes: List[str] = Field(
        default_factory=list, description="List of scopes/permissions"
    )
    type: str = Field(..., description="Token type, e.g., 'access' or 'refresh'")

    model_config = {
        "json_schema_extra": {
            "example": {
                "sub": "user@example.com",
                "exp": 1672444800,
                "iat": 1672441200,
                "jti": "unique-token-id",
                "scopes": ["read:user", "write:user"],
                "type": "access",
            }
        }
    }


class TokenPair(BaseModel):
    """Pair of access and refresh tokens."""

    access_token: str = Field(..., description="Short-lived access token")
    refresh_token: str = Field(..., description="Long-lived refresh token")
    token_type: str = Field("bearer", description="Token type, typically 'bearer'")

    model_config = {
        "json_schema_extra": {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
            }
        }
    }


class PasswordVerificationResult(BaseModel):
    """Result of password verification."""

    is_valid: bool = Field(..., description="Whether the password is valid")
    needs_update: bool = Field(
        False, description="Whether the password hash needs to be updated"
    )

    model_config = {
        "json_schema_extra": {"example": {"is_valid": True, "needs_update": False}}
    }
