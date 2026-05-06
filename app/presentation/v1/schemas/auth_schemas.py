"""Authentication schemas for enhanced Swagger documentation."""

from __future__ import annotations

from typing import Optional, List, Dict, Any

from pydantic import BaseModel, Field, EmailStr


from app.domain.enums import AdminRoleEnum, OrgUserRoleEnum


class LoginRequestSchema(BaseModel):
    """Login request schema for Swagger documentation.

    The identifier can be either an email address or username.
    The system will automatically detect the format and handle it accordingly.
    """

    identifier: str = Field(
        ...,
        description="Email address or username for authentication",
        json_schema_extra={"example": "admin@example.com or johndoe"},
        min_length=3,
        max_length=255,
    )

    password: str = Field(
        ...,
        description="User password",
        json_schema_extra={"example": "password123", "format": "password"},
        min_length=8,
        max_length=128,
    )


class AdminLoginResponseSchema(BaseModel):
    """Admin login response schema."""

    access_token: str = Field(
        ...,
        description="JWT access token for API authentication",
        json_schema_extra={"example": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."},
    )

    refresh_token: str = Field(
        ...,
        description="JWT refresh token for token renewal",
        json_schema_extra={"example": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."},
    )

    token_type: str = Field(
        default="bearer",
        description="Token type",
        json_schema_extra={"example": "bearer"},
    )

    expires_in: int = Field(
        ...,
        description="Access token expiration time in seconds",
        json_schema_extra={"example": 900},
    )

    id: int = Field(..., description="User ID", json_schema_extra={"example": 1})

    email: EmailStr = Field(
        ...,
        description="User email address",
        json_schema_extra={"example": "admin@example.com"},
    )

    name: str = Field(
        ..., description="User full name", json_schema_extra={"example": "John Doe"}
    )

    username: str = Field(
        ..., description="Username", json_schema_extra={"example": "johndoe"}
    )

    role: str = Field(
        ...,
        description="User role",
        json_schema_extra={"example": AdminRoleEnum.ADMIN.value},
    )

    last_login_at: Optional[str] = Field(
        default=None,
        description="Last login timestamp",
        json_schema_extra={"example": "2025-12-01T09:00:00Z"},
    )


class OrgUserLoginResponseSchema(BaseModel):
    """Organization user login response schema."""

    access_token: str = Field(
        ...,
        description="JWT access token for API authentication",
        json_schema_extra={"example": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."},
    )

    refresh_token: str = Field(
        ...,
        description="JWT refresh token for token renewal",
        json_schema_extra={"example": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."},
    )

    token_type: str = Field(
        default="bearer",
        description="Token type",
        json_schema_extra={"example": "bearer"},
    )

    expires_in: int = Field(
        ...,
        description="Access token expiration time in seconds",
        json_schema_extra={"example": 900},
    )

    user: Dict[str, Any] = Field(
        ...,
        description="User information",
        json_schema_extra={
            "example": {
                "id": 123,
                "email": "user@example.com",
                "username": "user123",
                "name": "Jane Smith",
                "role": OrgUserRoleEnum.USER.value,
                "permissions": ["analytics:view", "reports:view"],
                "organization_id": 1,
                "is_active": True,
                "created_at": "2025-11-01T10:00:00Z",
                "updated_at": "2025-12-01T08:30:00Z",
            }
        },
    )


class LogoutResponseSchema(BaseModel):
    """Logout response schema."""

    message: str = Field(
        default="Logged out successfully",
        description="Logout status message",
        json_schema_extra={"example": "Logged out successfully"},
    )


class AuthenticationErrorSchema(BaseModel):
    """Authentication error response schema."""

    detail: str = Field(
        ...,
        description="Error description",
        json_schema_extra={"example": "Invalid credentials"},
    )

    code: str = Field(
        ...,
        description="Error code for programmatic handling",
        json_schema_extra={"example": "INVALID_CREDENTIALS"},
    )

    timestamp: Optional[str] = Field(
        default=None,
        description="Error timestamp",
        json_schema_extra={"example": "2025-12-01T09:00:00Z"},
    )


class CSRFTokenSchema(BaseModel):
    """CSRF token schema for cookie-based authentication."""

    csrf_token: str = Field(
        ...,
        description="CSRF token for cookie-based requests",
        json_schema_extra={"example": "abc123def456ghi789"},
    )

    expires_in: int = Field(
        ...,
        description="CSRF token expiration time in seconds",
        json_schema_extra={"example": 900},
    )


class HybridAuthInfoSchema(BaseModel):
    """Hybrid authentication information schema."""

    auth_methods: List[str] = Field(
        ...,
        description="Supported authentication methods",
        json_schema_extra={"example": ["bearer_token", "secure_cookies"]},
    )

    cookie_config: Dict[str, Any] = Field(
        ...,
        description="Cookie configuration information",
        json_schema_extra={
            "example": {
                "access_token_name": "access_token",
                "refresh_token_name": "refresh_token",
                "csrf_token_name": "csrf_token",
                "secure": True,
                "http_only": True,
                "same_site": "strict",
            }
        },
    )

    csrf_protection: bool = Field(
        ...,
        description="Whether CSRF protection is enabled",
        json_schema_extra={"example": True},
    )

    token_lifetimes: Dict[str, int] = Field(
        ...,
        description="Token lifetime configuration in seconds",
        json_schema_extra={
            "example": {
                "access_token": 3600,
                "refresh_token": 2592000,
                "csrf_token": 900,
            }
        },
    )


class AuthMethodExampleSchema(BaseModel):
    """Authentication method examples for documentation."""

    method: str = Field(
        ...,
        description="Authentication method name",
        json_schema_extra={"example": "Bearer Token"},
    )

    description: str = Field(
        ...,
        description="Description of the authentication method",
        json_schema_extra={"example": "Standard JWT bearer token authentication"},
    )

    headers: Dict[str, str] = Field(
        ...,
        description="Required headers for this method",
        json_schema_extra={"example": {"Authorization": "Bearer your-token-here"}},
    )

    curl_example: str = Field(
        ...,
        description="cURL command example",
        json_schema_extra={
            "example": "curl -H 'Authorization: Bearer your-token' https://api.example.com/protected"
        },
    )

    use_case: str = Field(
        ...,
        description="When to use this method",
        json_schema_extra={"example": "Recommended for API and mobile applications"},
    )


class AuthResponseExampleSchema(BaseModel):
    """Authentication response examples for documentation."""

    method: str = Field(
        ...,
        description="Authentication method name",
        json_schema_extra={"example": "Bearer Token"},
    )

    description: str = Field(
        ...,
        description="Description of the authentication response",
        json_schema_extra={"example": "JWT tokens returned in response body"},
    )

    headers: Dict[str, str] = Field(
        ...,
        description="Response headers",
        json_schema_extra={"example": {"Content-Type": "application/json"}},
    )

    cookies: List[str] = Field(
        ...,
        description="Cookies set by this method",
        json_schema_extra={"example": ["access_token", "refresh_token"]},
    )

    curl_example: str = Field(
        ...,
        description="cURL command to test the response",
        json_schema_extra={
            "example": "curl -v -X POST https://api.example.com/auth/login -d 'username=admin&password=pass'"
        },
    )

    use_case: str = Field(
        ...,
        description="When this response type is used",
        json_schema_extra={"example": "Standard login response for web applications"},
    )


class CookieAuthExampleSchema(BaseModel):
    """Cookie-based authentication example schema."""

    method: str = Field(
        ...,
        description="Authentication method name",
        json_schema_extra={"example": "Secure Cookies"},
    )

    description: str = Field(
        ...,
        description="Method description",
        json_schema_extra={
            "example": "Use secure HTTP-only cookies with CSRF protection"
        },
    )

    headers: Dict[str, str] = Field(
        ...,
        description="Required headers",
        json_schema_extra={
            "example": {
                "Content-Type": "application/json",
                "X-CSRF-Token": "abc123def456",
            }
        },
    )

    cookies: List[str] = Field(
        ...,
        description="Required cookies",
        json_schema_extra={
            "example": [
                "access_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "csrf_token=abc123def456",
            ]
        },
    )

    curl_example: str = Field(
        ...,
        description="cURL command example",
        json_schema_extra={
            "example": 'curl -X GET "http://localhost:8000/api/v1/admin-users/me" -b cookies.txt -H "X-CSRF-Token: TOKEN"'
        },
    )

    use_case: str = Field(
        ...,
        description="Best use case for this method",
        json_schema_extra={"example": "Web browsers, single-page applications"},
    )
