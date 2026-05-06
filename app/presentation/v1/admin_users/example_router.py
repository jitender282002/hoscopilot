from typing import Optional, TYPE_CHECKING, List

from fastapi import APIRouter, Depends, status

from app.core.auth import (
    get_current_superadmin_entity,
)
from app.core.decorators.response_handler import api_response
from app.core.responses import (
    SuccessResponse,
    PaginatedResponse
)

if TYPE_CHECKING:
    from .types import (
        CreateAdminDTO,
        UpdateAdminDTO,
        ActivateUserDTO,
        DeactivateUserDTO,
        BulkCreateUsersDTO,
        ListAdminUserDTO,
        SortField,
        SortOrder,
        AdminResponseDTO,
        AdminListResponseDTO,
        BulkCreateResultDTO,
        AdminRoleEnum,
    )

# Import actual types for runtime
from app.application.admin_users.dto.request import (
    CreateAdminDTO,
    UpdateAdminDTO,
    ActivateUserDTO,
    DeactivateUserDTO,
    BulkCreateUsersDTO,
)
from app.application.admin_users.dto.response.admin import (
    AdminResponseDTO,
    AdminListResponseDTO,
)
from app.presentation.v1.admin_users.schemas.response_dto import (
    BulkCreateResultDTO,
)
from app.domain.enums import AdminRoleEnum
from app.application.admin_users.dto.request.list import SortField, SortOrder
from app.application.admin_users.dto.request.list import ListAdminUserDTO

from .dependencies import (
    list_admin_users_use_case,
    update_admin_user_use_case,
    activate_user_use_case,
    deactivate_user_use_case,
    bulk_create_users_use_case,
    get_admin_by_id_use_case,
    create_admin_user_use_case,
    get_current_admin_user,
)

router = APIRouter(
    prefix="/admin-users",
    tags=["Admin Users"],
)


@router.post(
    "",
    response_model=SuccessResponse[AdminResponseDTO],
    status_code=status.HTTP_201_CREATED,
)
@api_response(
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[AdminResponseDTO],
    message="Admin user created successfully"
)
async def create_admin_user(
    payload: CreateAdminDTO,
    use_case=Depends(create_admin_user_use_case),
    created_by=Depends(get_current_superadmin_entity),
) -> AdminResponseDTO:
    """
    Create a new admin user.

    - **name**: Full name of the admin user
    - **email**: Email address (must be unique)
    - **username**: Username (must be unique)
    - **password**: Password (will be hashed)
    - **role**: Admin role (default: ADMIN)
    - **is_active**: Whether the user is active (default: True)
    """
    return await use_case.execute(payload, created_by=created_by)


@router.get(
    "",
    response_model=PaginatedResponse[AdminListResponseDTO],
)
@api_response(
    status_code=status.HTTP_200_OK,
    response_model=PaginatedResponse[AdminListResponseDTO],
    message="Admin users retrieved successfully"
)
async def list_admin_users(
    page: int = 1,
    size: int = 20,
    sort_field: SortField = SortField.CREATED_AT,
    sort_order: SortOrder = SortOrder.DESC,
    search: Optional[str] = None,
    role: Optional[AdminRoleEnum] = None,
    is_active: Optional[bool] = None,
    use_case=Depends(list_admin_users_use_case),
    current_admin=Depends(get_current_admin_user),
) -> tuple[List[AdminListResponseDTO], int]:
    """
    List admin users with pagination and filtering.

    - **page**: Page number (default: 1)
    - **size**: Number of items per page (default: 20)
    - **sort_field**: Field to sort by (default: CREATED_AT)
    - **sort_order**: Sort order (default: DESC)
    - **search**: Search term for name, email, or username
    - **role**: Filter by admin role
    - **is_active**: Filter by active status
    """
    filters = ListAdminUserDTO(
        page=page,
        size=size,
        sort_field=sort_field,
        sort_order=sort_order,
        search=search,
        role=role,
        is_active=is_active,
    )
    result = await use_case.execute(filters, current_user=current_admin)
    return result.items, result.total


@router.get(
    "/{user_id}",
    response_model=SuccessResponse[AdminResponseDTO],
)
@api_response(
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[AdminResponseDTO],
    message="Admin user retrieved successfully"
)
async def get_admin_user(
    user_id: str,
    use_case=Depends(get_admin_by_id_use_case),
    current_admin=Depends(get_current_admin_user),
) -> AdminResponseDTO:
    """
    Get admin user by ID.
    """
    return await use_case.execute(user_id, current_user=current_admin)


@router.put(
    "/{user_id}",
    response_model=SuccessResponse[AdminResponseDTO],
)
@api_response(
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[AdminResponseDTO],
    message="Admin user updated successfully"
)
async def update_admin_user(
    user_id: str,
    payload: UpdateAdminDTO,
    use_case=Depends(update_admin_user_use_case),
    current_admin=Depends(get_current_admin_user),
) -> AdminResponseDTO:
    """
    Update admin user information.
    """
    return await use_case.execute(user_id, payload, current_user=current_admin)


@router.post(
    "/{user_id}/deactivate",
    response_model=SuccessResponse[AdminResponseDTO],
)
@api_response(
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[AdminResponseDTO],
    message="Admin user deactivated successfully"
)
async def deactivate_admin_user(
    user_id: str,
    payload: DeactivateUserDTO,
    use_case=Depends(deactivate_user_use_case),
    current_admin=Depends(get_current_admin_user),
) -> AdminResponseDTO:
    """
    Deactivate an admin user.
    """
    return await use_case.execute(user_id, payload, current_user=current_admin)


@router.post(
    "/{user_id}/activate",
    response_model=SuccessResponse[AdminResponseDTO],
)
@api_response(
    status_code=status.HTTP_200_OK,
    response_model=SuccessResponse[AdminResponseDTO],
    message="Admin user activated successfully"
)
async def activate_admin_user(
    user_id: str,
    payload: ActivateUserDTO,
    use_case=Depends(activate_user_use_case),
    current_admin=Depends(get_current_admin_user),
) -> AdminResponseDTO:
    """
    Activate an admin user.
    """
    return await use_case.execute(user_id, payload, current_user=current_admin)


@router.post(
    "/bulk-create",
    response_model=SuccessResponse[BulkCreateResultDTO],
)
@api_response(
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[BulkCreateResultDTO],
    message="Bulk admin users creation completed"
)
async def bulk_create_admin_users(
    payload: BulkCreateUsersDTO,
    use_case=Depends(bulk_create_users_use_case),
    created_by=Depends(get_current_superadmin_entity),
) -> BulkCreateResultDTO:
    """
    Create multiple admin users in bulk.
    """
    return await use_case.execute(payload, created_by=created_by)
