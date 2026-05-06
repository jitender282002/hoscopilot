from __future__ import annotations

from typing import Optional

from fastapi import status
from pydantic import EmailStr

from app.core.exceptions import AppException


class OrgUserDomainError(AppException):
    """Base class for domain-level org user exceptions."""

    status_code = status.HTTP_400_BAD_REQUEST
    code = "ORG_USER_DOMAIN_ERROR"

    def __init__(self, detail: str, code: Optional[str] = None, **kwargs):
        # Treat any extra kwargs as metadata
        super().__init__(
            status_code=self.status_code,
            detail=detail,
            code=code or self.code,
            meta=kwargs if kwargs else None
        )


class OrgUserNotFoundError(OrgUserDomainError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "ORG_USER_NOT_FOUND"

    def __init__(
        self,
        user_id: Optional[int] = None,
        email: Optional[str] = None,
        organization_id: Optional[int] = None,
    ):
        detail = "Org user not found"
        if user_id:
            detail = f"Org user with ID {user_id} not found"
        elif email and organization_id:
            detail = f"Org user with email '{email}' in organization {organization_id} not found"
        elif email:
            detail = f"Org user with email '{email}' not found"
        super().__init__(
            detail, user_id=user_id, email=email, organization_id=organization_id
        )


class OrgUserAlreadyExistsError(OrgUserDomainError):
    status_code = status.HTTP_409_CONFLICT
    code = "ORG_USER_ALREADY_EXISTS"

    def __init__(
        self,
        email: Optional[EmailStr] = None,
        username: Optional[str] = None,
        organization_id: Optional[int] = None,
    ):
        detail = "Org user already exists"
        if email and organization_id:
            detail = f"Org user with email '{email}' already exists in organization {organization_id}"
        elif email:
            detail = f"Org user with email '{email}' already exists"
        elif username and organization_id:
            detail = f"Org user with username '{username}' already exists in organization {organization_id}"
        elif username:
            detail = f"Org user with username '{username}' already exists"
        super().__init__(
            detail, email=email, username=username, organization_id=organization_id
        )


class InvalidOrgUserCredentialsError(OrgUserDomainError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "INVALID_CREDENTIALS"

    def __init__(self, reason: str = "Invalid email/username or password"):
        super().__init__(reason, reason=reason)


class OrgUserInactiveError(OrgUserDomainError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "ORG_USER_INACTIVE"

    def __init__(self, user_id: Optional[int] = None):
        detail = (
            "Org user account is inactive"
            if user_id is None
            else f"Org user {user_id} is inactive"
        )
        super().__init__(detail, user_id=user_id)


class OrgUserPermissionDeniedError(OrgUserDomainError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "ORG_USER_PERMISSION_DENIED"

    def __init__(self, action: Optional[str] = None, reason: Optional[str] = None):
        detail = "Permission denied"
        if action:
            detail = f"You do not have permission to {action}"
            if reason:
                detail += f": {reason}"
        super().__init__(detail, action=action, reason=reason)


class OrgUserPasswordPolicyError(OrgUserDomainError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "INVALID_PASSWORD"

    def __init__(self, requirement: Optional[str] = None):
        detail = "Password does not meet security requirements"
        if requirement:
            detail += f" — {requirement}"
        super().__init__(detail, requirement=requirement)


class OrgUserStatusError(OrgUserDomainError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "INVALID_STATUS_TRANSITION"

    def __init__(self, current_status: str, target_status: str):
        detail = f"Cannot transition org user from {current_status} to {target_status}"
        super().__init__(
            detail, current_status=current_status, target_status=target_status
        )


class OrgUserPermissionError(OrgUserDomainError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "INVALID_PERMISSIONS"

    def __init__(self, permission: str, reason: Optional[str] = None):
        detail = f"Invalid permission '{permission}'"
        if reason:
            detail += f": {reason}"
        super().__init__(detail, permission=permission, reason=reason)


class OrganizationNotFoundError(OrgUserDomainError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "ORGANIZATION_NOT_FOUND"

    def __init__(self, organization_id: Optional[int] = None):
        detail = (
            "Organization not found"
            if organization_id is None
            else f"Organization with ID {organization_id} not found"
        )
        super().__init__(detail, organization_id=organization_id)


# Alias Compatibility — Good Practice To Keep
OrgUserAlreadyExists = OrgUserAlreadyExistsError
OrgUserNotFound = OrgUserNotFoundError


class MissingLoginFieldError(OrgUserDomainError):
    """Raised when neither email nor username is provided for login."""

    status_code = status.HTTP_400_BAD_REQUEST
    code = "MISSING_LOGIN_FIELD"

    def __init__(self):
        super().__init__("Email or username must be provided")

class InvalidInvitationDataError(OrgUserDomainError):
    """Raised when invitation data is invalid."""
    status_code = status.HTTP_400_BAD_REQUEST
    code = "INVALID_INVITATION_DATA"
    
    def __init__(self, message: str):
        super().__init__(message)
