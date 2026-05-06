from __future__ import annotations

from typing import Optional

from fastapi import status
from pydantic import EmailStr

from app.core.exceptions import AppException


class AdminDomainError(AppException):
    """Base class for domain-level admin exceptions."""

    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    code = "ADMIN_DOMAIN_ERROR"

    def __init__(self, detail: str, **meta):
        # meta contains useful context for logs / monitoring
        # Pass metadata as a single 'meta' dict to AppException (its signature expects meta=...)
        super().__init__(
            status_code=self.status_code, code=self.code, detail=detail, meta=meta
        )


class AdminNotFoundError(AdminDomainError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "ADMIN_NOT_FOUND"

    def __init__(self, admin_id: Optional[int] = None, email: Optional[str] = None):
        detail = (
            "Admin not found"
            if not admin_id and not email
            else f"Admin with ID {admin_id} not found"
            if admin_id
            else f"Admin with email '{email}' not found"
        )
        super().__init__(detail, admin_id=admin_id, email=email)


class AdminAlreadyExistsError(AdminDomainError):
    status_code = status.HTTP_409_CONFLICT
    code = "ADMIN_ALREADY_EXISTS"

    def __init__(
        self, email: Optional[EmailStr] = None, username: Optional[str] = None
    ):
        detail = (
            "Admin already exists"
            if not email and not username
            else f"Admin with email '{email}' already exists"
            if email and not username
            else f"Admin with username '{username}' already exists"
        )
        super().__init__(detail, email=email, username=username)


class InvalidAdminCredentialsError(AdminDomainError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "INVALID_CREDENTIALS"

    def __init__(self, reason: str = "Invalid email/username or password"):
        super().__init__(reason, reason=reason)


class AdminInactiveError(AdminDomainError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "ADMIN_INACTIVE"

    def __init__(self, admin_id: Optional[int] = None):
        detail = (
            "Admin account is inactive"
            if admin_id is None
            else f"Admin {admin_id} is inactive"
        )
        super().__init__(detail, admin_id=admin_id)


class AdminPermissionDeniedError(AdminDomainError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "PERMISSION_DENIED"

    def __init__(self, action: Optional[str] = None, reason: Optional[str] = None):
        detail = "Permission denied"
        if action:
            detail = f"You do not have permission to {action}"
            if reason:
                detail += f": {reason}"
        super().__init__(detail, action=action, reason=reason)


class AdminPasswordPolicyError(AdminDomainError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "INVALID_PASSWORD"

    def __init__(self, requirement: Optional[str] = None):
        detail = "Password does not meet security requirements"
        if requirement:
            detail += f" — {requirement}"
        super().__init__(detail, requirement=requirement)


# Alias Compatibility — Good Practice To Keep
AdminUserAlreadyExists = AdminAlreadyExistsError
AdminUserNotFound = AdminNotFoundError


class MissingLoginFieldError(AdminDomainError):
    """Raised when neither email nor username is provided for login."""

    status_code = status.HTTP_400_BAD_REQUEST
    code = "MISSING_LOGIN_FIELD"

    def __init__(self):
        super().__init__("Email or username must be provided")
