"""Organization Memberships Domain Exceptions."""

from __future__ import annotations

from app.core.exceptions import AppException


class OrgMembershipNotFoundError(AppException):
    """Raised when an organization membership is not found."""

    def __init__(self, membership_id: int):
        self.membership_id = membership_id
        super().__init__(
            status_code=404,
            detail=f"Organization membership not found: {membership_id}",
            code="ORG_MEMBERSHIP_NOT_FOUND"
        )


class OrgMembershipAlreadyExistsError(AppException):
    """Raised when trying to create a membership that already exists."""

    def __init__(self, org_user_id: int, organization_id: int):
        self.org_user_id = org_user_id
        self.organization_id = organization_id
        super().__init__(
            status_code=409,
            detail=f"Organization membership already exists for user {org_user_id} in organization {organization_id}",
            code="ORG_MEMBERSHIP_ALREADY_EXISTS"
        )


class InvalidOrgMembershipError(AppException):
    """Raised when organization membership data is invalid."""

    def __init__(self, message: str):
        super().__init__(
            status_code=400,
            detail=f"Invalid organization membership: {message}",
            code="INVALID_ORG_MEMBERSHIP"
        )


class OrgUserNotFoundError(AppException):
    """Raised when an org user is not found."""

    def __init__(self, org_user_id: int):
        self.org_user_id = org_user_id
        super().__init__(
            status_code=404,
            detail=f"Organization user not found: {org_user_id}",
            code="ORG_USER_NOT_FOUND"
        )


class OrganizationNotFoundError(AppException):
    """Raised when an organization is not found."""

    def __init__(self, organization_id: int):
        self.organization_id = organization_id
        super().__init__(
            status_code=404,
            detail=f"Organization not found: {organization_id}",
            code="ORGANIZATION_NOT_FOUND"
        )


class InvalidRoleChangeError(AppException):
    """Raised when trying to change to an invalid role."""

    def __init__(self, current_role: str, new_role: str):
        self.current_role = current_role
        self.new_role = new_role
        super().__init__(
            status_code=400,
            detail=f"Invalid role change from {current_role} to {new_role}",
            code="INVALID_ROLE_CHANGE"
        )


class MembershipAccessDeniedError(AppException):
    """Raised when user doesn't have access to membership operations."""

    def __init__(self, operation: str, membership_id: int):
        self.operation = operation
        self.membership_id = membership_id
        super().__init__(
            status_code=403,
            detail=f"Access denied to {operation} membership {membership_id}",
            code="MEMBERSHIP_ACCESS_DENIED"
        )
