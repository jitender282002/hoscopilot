"""DTOs for Permission module."""

from .request import (
    CreatePermissionDTO,
    UpdatePermissionDTO,
    GetPermissionDTO,
    ListPermissionsDTO,
    DeletePermissionDTO,
    ListPermissionResourcesDTO,
    ListPermissionActionsDTO,
    CheckPermissionDTO,
    GrantPermissionDTO,
    RevokePermissionDTO,
)

from .response import (
    PermissionResponseDTO,
    PermissionListResponseDTO,
    CreatePermissionResponseDTO,
    UpdatePermissionResponseDTO,
    DeletePermissionResponseDTO,
    PermissionResourceDTO,
    PermissionResourceListResponseDTO,
    PermissionActionDTO,
    PermissionActionListResponseDTO,
    PermissionCheckDTO,
    PermissionGrantResponseDTO,
    PermissionRevokeResponseDTO,
    PermissionStatsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreatePermissionDTO",
    "UpdatePermissionDTO",
    "GetPermissionDTO",
    "ListPermissionsDTO",
    "DeletePermissionDTO",
    "ListPermissionResourcesDTO",
    "ListPermissionActionsDTO",
    "CheckPermissionDTO",
    "GrantPermissionDTO",
    "RevokePermissionDTO",
    # Response DTOs
    "PermissionResponseDTO",
    "PermissionListResponseDTO",
    "CreatePermissionResponseDTO",
    "UpdatePermissionResponseDTO",
    "DeletePermissionResponseDTO",
    "PermissionResourceDTO",
    "PermissionResourceListResponseDTO",
    "PermissionActionDTO",
    "PermissionActionListResponseDTO",
    "PermissionCheckDTO",
    "PermissionGrantResponseDTO",
    "PermissionRevokeResponseDTO",
    "PermissionStatsResponseDTO",
]
