"""
Legacy Admin Auth API Compatibility Layer

Provides backward compatibility for old admin authentication endpoints.
Maps old endpoints to new admin-users API.

 DEPRECATED: These endpoints are deprecated and will be removed in a future version.
Please migrate to /api/v1/admin-users/* endpoints.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from loguru import logger
from pydantic import BaseModel, ValidationError

from app.application.admin_users.dto.request import (
    CreateAdminDTO,
    LoginAdminDTO,
    ChangePasswordDTO,
)
from app.application.admin_users.dto.request.list import (
    ListAdminUserDTO,
    SortField,
    SortOrder,
)
from app.core.auth.dependencies import (
    get_current_admin_entity,
    get_current_user,
    require_superadmin,
)
from app.core.config import get_settings
from app.core.constants import ADMIN_PASSWORD_RESET_PATH
from app.core.exceptions import NotFoundException, BadRequestException
from app.domain.admin_users.exceptions import AdminNotFoundError, AdminInactiveError
from app.domain.enums import AdminRoleEnum
from app.presentation.v1.admin_users.dependencies import (
    create_admin_user_use_case,
    login_use_case,
    change_password_use_case,
    list_admin_users_use_case,
    delete_admin_user_use_case,
    reset_password_use_case,
    request_password_reset_use_case,
)

router = APIRouter(
    prefix="/auth",
    tags=[" Legacy Admin Auth (Deprecated)"],
)


from .utils import safe_isoformat, LegacySuccessResponse


# Legacy request/response models
class LegacyAdminLoginRequest(BaseModel):
    """Legacy login request format"""

    username: str
    password: str


class LegacyAdminLoginResponse(BaseModel):
    """Legacy login response format"""

    access_token: str
    expires_in: int
    token_type: str = "bearer"


class LegacyAdminCreateRequest(BaseModel):
    """Legacy admin create request format"""

    email: str
    username: str
    password: str


class LegacyAdminRead(BaseModel):
    """Legacy admin read format"""

    id: int
    email: str
    username: str
    is_active: bool


class LegacyAdminChangePasswordRequest(BaseModel):
    """Legacy password change request format"""

    old_password: str
    new_password: str


class LegacyAdminForgotPasswordRequest(BaseModel):
    """Legacy forgot password request format"""

    email: str


class LegacyAdminResetPasswordRequest(BaseModel):
    """Legacy reset password request format"""

    token: str
    new_password: str


@router.post(
    "/login",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_admin_login(
    payload: LegacyAdminLoginRequest,
    request: Request,
    use_case=Depends(login_use_case),
):
    """
    Legacy admin login endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/admin-users/auth/login

    Migration notes:
    - Response now includes refresh_token
    - Response includes full user profile
    """
    logger.warning(
        "Legacy API called: POST /api/v1/admin/auth/login - "
        "Please migrate to POST /api/v1/admin-users/auth/login"
    )

    try:
        # Convert legacy request to new format
        new_payload = LoginAdminDTO(
            identifier=payload.username,
            password=payload.password,
        )
    except ValidationError as e:
        # Extract the error message
        error_msgs = []
        for err in e.errors():
            msg = err["msg"]
            if "Value error," in msg:
                msg = msg.replace("Value error, ", "")
            error_msgs.append(msg)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="; ".join(error_msgs)
        )

    # Call new API
    result = await use_case.execute(new_payload)

    # Convert to legacy response format
    legacy_response = {
        "success": True,
        "message": "Login successful",
        "data": {
            "access_token": result.access_token,
            "expires_in": 3600,  # Default from old API
            "token_type": "bearer",
        },
    }

    return legacy_response


@router.post(
    "/create",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_admin_create(
    payload: LegacyAdminCreateRequest,
    use_case=Depends(create_admin_user_use_case),
    current_user=Depends(
        get_current_user
    ),  # Relaxed dependency: check token, don't fetch DB entity
):
    """
    Legacy admin create endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/admin-users

    Migration notes:
    - New API requires 'name' field
    - New API supports role assignment
    - New API supports is_active flag
    """
    logger.warning(
        "Legacy API called: POST /api/v1/admin/auth/create - "
        "Please migrate to POST /api/v1/admin-users"
    )

    # 1. Enforce Super Admin Role (Old framework behavior)
    # The token must have superadmin role, even if the user isn't in DB (e.g. from previous seeding)
    if not current_user.has_role(AdminRoleEnum.SUPERADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to perform this action",
        )

    from app.domain.admin_users.entities import AdminUser
    from app.domain.shared.value_objects.email import Email
    from app.domain.shared.value_objects.username import Username
    from app.domain.shared.value_objects.hashed_password import HashedPassword

    # 2. Construct transient Admin User entity for Audit Logging
    # We use data from the token because the DB record might be missing (causing 404 in strict mode)
    try:
        created_by_entity = AdminUser(
            id=int(current_user.id),
            email=Email(current_user.email)
            if current_user.email
            else Email("unknown@example.com"),
            username=Username(getattr(current_user, "username", "unknown")),
            password=HashedPassword(
                "dummy_hash_auth_token_verified"
            ),  # Placeholder, not used
            role=current_user.role,
            is_active=True,
        )
    except Exception as e:
        logger.warning(f"Failed to construct transient admin entity from token: {e}")
        # Fallback to None if construction fails, though use case might log '0'
        created_by_entity = None

    try:
        # Convert legacy request to new format
        # Generate name from username as fallback
        new_payload = CreateAdminDTO(
            name=payload.username,  # Use username as name for backward compatibility
            email=payload.email,
            username=payload.username,
            password=payload.password,
            role=AdminRoleEnum.ADMIN,  # Default role
            is_active=True,  # Default active
        )
    except ValidationError as e:
        # Extract the error message
        error_msgs = []
        for err in e.errors():
            msg = err["msg"]
            if "Value error," in msg:
                msg = msg.replace("Value error, ", "")
            error_msgs.append(msg)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="; ".join(error_msgs)
        )

    # Call new API
    result = await use_case.execute(new_payload, created_by=created_by_entity)

    # Convert to legacy response format
    legacy_response = {
        "success": True,
        "message": "Admin created",
        "data": {
            "id": result.id,
            "email": result.email.value
            if hasattr(result.email, "value")
            else str(result.email),
            "username": result.username.value
            if hasattr(result.username, "value")
            else str(result.username),
            "is_active": 1
            if result.is_active
            else 0,  # Convert boolean to integer for old framework compatibility
        },
    }

    return legacy_response


@router.post(
    "/change-password",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_admin_change_password(
    payload: LegacyAdminChangePasswordRequest,
    current_admin=Depends(get_current_admin_entity),
    use_case=Depends(change_password_use_case),
):
    """
    Legacy admin change password endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/admin-users/change-password

    Migration notes:
    - New API requires confirm_password field
    - Field 'old_password' renamed to 'current_password'
    """
    logger.warning(
        "Legacy API called: POST /api/v1/admin/auth/change-password - "
        "Please migrate to POST /api/v1/admin-users/change-password"
    )

    try:
        # Convert legacy request to new format
        new_payload = ChangePasswordDTO(
            current_password=payload.old_password,
            new_password=payload.new_password,
            confirm_password=payload.new_password,  # Auto-confirm for backward compatibility
        )
    except ValidationError as e:
        # Extract the error message
        error_msgs = []
        for err in e.errors():
            msg = err["msg"]
            if "Value error," in msg:
                msg = msg.replace("Value error, ", "")
            error_msgs.append(msg)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="; ".join(error_msgs)
        )

    # Call new API
    _ = await use_case.execute(
        admin_id=current_admin.id,
        payload=new_payload,
        current_admin=current_admin,
    )

    # Convert to legacy response format
    legacy_response = {
        "success": True,
        "message": "Password changed successfully",
        "data": {},
    }

    return legacy_response


@router.post(
    "/forgot-password",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_forgot_password(
    payload: LegacyAdminForgotPasswordRequest,
    use_case=Depends(request_password_reset_use_case),
    settings=Depends(get_settings),
):
    """
    Legacy forgot password endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/password-reset-tokens/forgot-password

    Migration notes:
    - Endpoint moved to password-reset-tokens module
    """
    logger.warning(
        "Legacy API called: POST /api/v1/admin/auth/forgot-password - "
        "Please migrate to POST /api/v1/password-reset-tokens/forgot-password"
    )

    # Import here to avoid circular dependency
    from app.application.admin_users.dto.request import RequestPasswordResetDTO

    try:
        # Convert legacy request to new format
        new_payload = RequestPasswordResetDTO(email=payload.email)
    except ValidationError as e:
        # Extract the error message
        error_msgs = []
        for err in e.errors():
            msg = err["msg"]
            if "Value error," in msg:
                msg = msg.replace("Value error, ", "")
            error_msgs.append(msg)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="; ".join(error_msgs)
        )

    # Call new API
    reset_url = f"{settings.FRONTEND_URL}{ADMIN_PASSWORD_RESET_PATH}"
    await use_case.execute(new_payload, reset_url)

    # Convert to legacy response format
    legacy_response = {
        "success": True,
        "message": "If the email exists, a password reset link has been sent",
        "data": None,
    }

    return legacy_response


@router.post(
    "/reset-password",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_reset_password(
    payload: LegacyAdminResetPasswordRequest,
    use_case=Depends(reset_password_use_case),
):
    """
    Legacy reset password endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/password-reset-tokens/reset-password

    Migration notes:
    - Endpoint moved to password-reset-tokens module
    - New API requires confirm_password field
    """
    logger.warning(
        "Legacy API called: POST /api/v1/admin/auth/reset-password - "
        "Please migrate to POST /api/v1/password-reset-tokens/reset-password"
    )

    # Import here to avoid circular dependency
    from app.application.admin_users.dto.request import ResetPasswordDTO

    try:
        # Convert legacy request to new format
        new_payload = ResetPasswordDTO(
            token=payload.token,
            new_password=payload.new_password,
            confirm_password=payload.new_password,  # Auto-confirm for backward compatibility
        )
    except ValidationError as e:
        # Extract the error message
        error_msgs = []
        for err in e.errors():
            msg = err["msg"]
            if "Value error," in msg:
                msg = msg.replace("Value error, ", "")
            error_msgs.append(msg)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="; ".join(error_msgs)
        )

    try:
        # Call new API
        await use_case.execute(new_payload)
    except ValueError as e:
        # Extract meaningful error message for end user
        error_msg = str(e)
        if "Value error," in error_msg:
            error_msg = error_msg.replace("Value error, ", "")

        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_msg)

    # Convert to legacy response format
    legacy_response = {
        "success": True,
        "message": "Password reset successfully",
        "data": {},
    }

    return legacy_response


@router.get(
    "/me",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_get_current_admin(
    current_admin=Depends(get_current_admin_entity),
):
    """
    Legacy get current admin endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    GET /api/v1/admin-users/me

    Migration notes:
    - New API returns more detailed user information
    """
    logger.warning(
        "Legacy API called: GET /api/v1/admin/auth/me - "
        "Please migrate to GET /api/v1/admin-users/me"
    )

    # Convert to legacy response format
    # Note: old framework returns AdminRead which includes role and created_at
    # is_active should be integer (0/1) to match old framework, not boolean
    legacy_response = {
        "success": True,
        "message": "OK",
        "data": {
            "id": current_admin.id,
            "email": current_admin.email.value
            if hasattr(current_admin.email, "value")
            else str(current_admin.email),
            "username": current_admin.username.value
            if hasattr(current_admin.username, "value")
            else str(current_admin.username),
            "is_active": 1
            if current_admin.is_active
            else 0,  # Convert boolean to integer for old framework compatibility
            "role": current_admin.role.value
            if hasattr(current_admin.role, "value")
            else str(current_admin.role),
            "created_at": current_admin.created_at.isoformat()
            if hasattr(current_admin, "created_at") and current_admin.created_at
            else None,
        },
    }

    return legacy_response


@router.get(
    "/users",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_list_admin_users(
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    limit: int = Query(20, ge=1, le=100, description="Number of items per page"),
    email: Optional[str] = Query(None, description="Filter by email (partial match)"),
    username: Optional[str] = Query(
        None, description="Filter by username (partial match)"
    ),
    status: Optional[str] = Query(
        None, description="Filter by status (active/inactive)"
    ),
    role: Optional[str] = Query(None, description="Filter by role (admin/superadmin)"),
    sort_by: Optional[str] = Query("created_at", description="Sort by field"),
    sort_order: Optional[str] = Query("desc", description="Sort order (asc or desc)"),
    use_case=Depends(list_admin_users_use_case),
    _auth=Depends(
        get_current_admin_entity
    ),  # Old framework: require_admin_token (any admin)
):
    """
    Legacy list admin users endpoint.

    DEPRECATED: This endpoint is deprecated. Please use:
    GET /api/v1/admin-users

    Migration notes:
    - New API has enhanced filtering and sorting options
    """
    logger.warning(
        "Legacy API called: GET /api/v1/admin/auth/users - "
        "Please migrate to GET /api/v1/admin-users"
    )

    # Map legacy status filter strings to boolean
    is_active_filter = None
    if status:
        if status.lower() == "active":
            is_active_filter = True
        elif status.lower() == "inactive":
            is_active_filter = False

    # Map legacy role filter
    role_enum = None
    if role:
        try:
            # Try to match case-insensitive
            role_enum = AdminRoleEnum(role.lower())
        except ValueError:
            # If invalid role, we might want to return empty list or ignore
            # Legacy behavior suggests exact match or ignore
            pass

    # Create DTO for new API
    # Combine search terms if multiple provided (new API only has single search field usually,
    # but let's check if DTO supports specific fields.
    # ListAdminUserDTO has: search, role, is_active, created_after, sort_by, sort_order
    # It seems missing explicit 'username'/'email' usage, usually 'search' covers both.

    search_term = None
    if username:
        search_term = username
    elif email:
        search_term = email

    payload = ListAdminUserDTO(
        page=page,
        limit=limit,
        # search=search_term,  # Don't use search for specific field filters
        email=email,  # Map directly to email field
        username=username,  # Map directly to username field
        role=role_enum,
        is_active=is_active_filter,
        sort_by=SortField(sort_by)
        if sort_by in [e.value for e in SortField]
        else SortField.CREATED_AT,
        sort_order=SortOrder(sort_order)
        if sort_order in [e.value for e in SortOrder]
        else SortOrder.DESC,
        include_inactive=True,  # Allow all users unless filtered by status
    )

    # Call new API
    result = await use_case.execute(payload)

    # Convert to legacy response format
    # Old framework returns PaginatedAdminUserResponse with data and pagination
    legacy_response = {
        "success": True,
        "message": "Admin users retrieved successfully",
        "data": {
            "data": [
                {
                    "id": admin.id,
                    "email": admin.email.value
                    if hasattr(admin.email, "value")
                    else str(admin.email),
                    "username": admin.username.value
                    if hasattr(admin.username, "value")
                    else str(admin.username),
                    "is_active": 1
                    if admin.is_active
                    else 0,  # Convert boolean to integer for old framework compatibility
                    "role": admin.role.value
                    if hasattr(admin.role, "value")
                    else str(admin.role),
                    "created_at": safe_isoformat(admin.created_at),
                }
                for admin in result.items
            ],
            "pagination": {
                "total": result.pagination.total,
                "page": result.pagination.page,
                "page_size": result.pagination.page_size,
                "total_pages": (
                    result.pagination.total + result.pagination.page_size - 1
                )
                // result.pagination.page_size,
            },
        },
    }

    return legacy_response


@router.delete(
    "/users/{admin_id}",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_delete_admin_user(
    admin_id: int,
    use_case=Depends(delete_admin_user_use_case),
    current_admin=Depends(get_current_admin_entity),
    _auth=Depends(require_superadmin),  # Old framework: require_super_admin
):
    """
    Legacy delete admin user endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    DELETE /api/v1/admin-users/{admin_id}

    Migration notes:
    - New API performs soft delete by default
    - Use DELETE /api/v1/admin-users/{admin_id}/permanent for hard delete
    """
    logger.warning(
        f"Legacy API called: DELETE /api/v1/admin/auth/users/{admin_id} - "
        f"Please migrate to DELETE /api/v1/admin-users/{admin_id}"
    )

    try:
        # Call new API (soft delete)
        await use_case.execute(admin_id, deleted_by=current_admin)

        # Convert to legacy response format
        legacy_response = {
            "success": True,
            "message": "Admin user deleted successfully",
            "data": None,
        }

        return legacy_response

    except AdminNotFoundError as e:
        raise NotFoundException(detail=e.detail, code=e.code, meta=e.meta) from e
    except AdminInactiveError as e:
        raise BadRequestException(detail=e.detail, code=e.code, meta=e.meta) from e
    except ValueError as e:
        # Handle generic ValueError from use case
        error_msg = str(e)
        if "already deleted" in error_msg.lower():
            raise BadRequestException(
                detail=error_msg, code="ADMIN_ALREADY_DELETED"
            ) from e
        elif "cannot delete your own account" in error_msg.lower():
            raise BadRequestException(
                detail=error_msg, code="SELF_DELETION_FORBIDDEN"
            ) from e
        else:
            raise BadRequestException(detail=error_msg, code="VALIDATION_ERROR") from e
