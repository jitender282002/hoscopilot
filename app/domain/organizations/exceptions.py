from __future__ import annotations

from typing import Optional

from app.core.exceptions import AppException


class OrganizationNotFoundError(AppException):
    """Organization not found error."""

    def __init__(self, organization_id: int) -> None:
        self.organization_id = organization_id
        super().__init__(
            status_code=404,
            detail=f"Organization with ID {organization_id} not found",
            code="ORG_NOT_FOUND",
        )


class OrganizationAlreadyExistsError(AppException):
    """Organization already exists error."""

    def __init__(
        self, name: Optional[str] = None, organization_id: Optional[int] = None
    ) -> None:
        if name:
            detail = f"Organization with name '{name}' already exists"
        elif organization_id:
            detail = f"Organization with ID {organization_id} already exists"
        else:
            detail = "Organization already exists"

        super().__init__(
            status_code=409,
            detail=detail,
            code="ORG_ALREADY_EXISTS",
        )


class OrganizationInactiveError(AppException):
    """Organization is inactive error."""

    def __init__(self, organization_id: int) -> None:
        self.organization_id = organization_id
        super().__init__(
            status_code=403,
            detail=f"Organization {organization_id} is inactive",
            code="ORG_INACTIVE",
        )


class OrganizationAlreadyActiveError(AppException):
    """Organization is already active error."""

    def __init__(self, organization_id: int) -> None:
        self.organization_id = organization_id
        super().__init__(
            status_code=409,
            detail=f"Organization {organization_id} is already active",
            code="ORG_ALREADY_ACTIVE",
        )


class OrganizationAlreadyInactiveError(AppException):
    """Organization is already inactive error."""

    def __init__(self, organization_id: int) -> None:
        self.organization_id = organization_id
        super().__init__(
            status_code=409,
            detail=f"Organization {organization_id} is already inactive",
            code="ORG_ALREADY_INACTIVE",
        )


class OrganizationNameEmptyError(AppException):
    """Organization name cannot be empty error."""

    def __init__(self) -> None:
        super().__init__(
            status_code=400,
            detail="Organization name cannot be empty",
            code="ORG_NAME_EMPTY",
        )


class OrganizationAlreadyDeletedError(AppException):
    """Organization is already deleted error."""

    def __init__(self, organization_id: int) -> None:
        self.organization_id = organization_id
        super().__init__(
            status_code=409,
            detail=f"Organization {organization_id} is already deleted",
            code="ORG_ALREADY_DELETED",
        )


class OrganizationNotDeletedError(AppException):
    """Organization is not deleted error."""

    def __init__(self, organization_id: int) -> None:
        self.organization_id = organization_id
        super().__init__(
            status_code=409,
            detail=f"Organization {organization_id} is not deleted",
            code="ORG_NOT_DELETED",
        )


class OrganizationExternalRefExistsError(AppException):
    """Organization external reference already exists error."""

    def __init__(self, external_ref: str) -> None:
        self.external_ref = external_ref
        super().__init__(
            status_code=409,
            detail=f"Organization with external reference '{external_ref}' already exists",
            code="ORG_EXTERNAL_REF_EXISTS",
        )

class InvalidOrganizationOperationError(AppException):
    """Invalid operation on organization."""

    def __init__(self, message: str) -> None:
        super().__init__(
            status_code=400,
            detail=message,
            code="INVALID_ORG_OPERATION",
        )
