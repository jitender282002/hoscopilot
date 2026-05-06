"""Security validation utilities for the application."""
import re
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, validator


class TokenRequest(BaseModel):
    """Validation model for token requests."""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8)
    client_id: Optional[str] = None
    grant_type: str

    @validator('password')
    def validate_password_strength(cls, v):
        """Validate password meets strength requirements."""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one number')
        return v

class RefreshTokenRequest(BaseModel):
    """Validation model for refresh token requests."""
    refresh_token: str
    client_id: Optional[str] = None

def validate_token_request(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate token request data."""
    return TokenRequest(**data).dict()

def validate_refresh_token(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate refresh token request data."""
    return RefreshTokenRequest(**data).dict()
