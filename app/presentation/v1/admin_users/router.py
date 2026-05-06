from datetime import datetime
from typing import Optional, TYPE_CHECKING

from fastapi import APIRouter, Depends, status, HTTPException, Response, Request
from loguru import logger

from app.core.auth.context_auth_helpers import require_authenticated
from app.core.auth import CurrentUser, get_current_user_for_audit
from app.core.config import Settings
from app.core.constants import ADMIN_PASSWORD_RESET_PATH
from app.core.middleware.rbac import (
    RequireAuthenticated,
    RequireAdmin,
    RequireSuperAdmin,
)
from app.presentation.v1.admin_users.dependencies import _provide_use_case

if TYPE_CHECKING:
    from .types import (
        CreateAdminDTO,
        UpdateAdminDTO,
        LoginAdminDTO,
        ChangeRoleDTO,
        ActivateUserDTO,
        DeactivateUserDTO,
        PermanentlyDeleteUserDTO,
        RevokeAllSessionsDTO,
        GeneratePasswordResetLinkDTO,
        BulkCreateUsersDTO,
        ListAdminUserDTO,
        SortField,
        SortOrder,
        AdminResponseDTO,
        AdminListResponseDTO,
        BulkCreateResultDTO,
        AdminLoginResponseDTO,
        PermanentDeleteResponseDTO,
        AdminRoleEnum,
        RefreshTokenDTO,
    )

# Import actual types for runtime
from app.application.admin_users.dto.request import (
    CreateAdminDTO,
    UpdateAdminDTO,
    LoginAdminDTO,
    ChangePasswordDTO,
    ChangeRoleDTO,
    ActivateUserDTO,
    DeactivateUserDTO,
    PermanentlyDeleteUserDTO,
    RevokeAllSessionsDTO,
    GeneratePasswordResetLinkDTO,
    RequestPasswordResetDTO,
    ResetPasswordDTO,
    SendOrgUserPasswordResetDTO,
)
from app.application.admin_users.dto.request.create import BulkCreateUsersDTO
from app.application.admin_users.dto.request.list import (
    ListAdminUserDTO,
    SortField,
    SortOrder,
)
from app.application.admin_users.dto.response.admin import (
    AdminResponseDTO,
    AdminListResponseDTO,
)
from app.application.admin_users.dto.response.auth import (
    AdminLoginResponseDTO,
    PermanentDeleteResponseDTO,
)
from app.presentation.v1.admin_users.schemas.response_dto import BulkCreateResultDTO
from app.domain.enums import AdminRoleEnum
from app.application.org_users.dto.request.role_management import (
    UserRoleResponseDTO,
)
from app.application.admin_users.dto.request.refresh_token import RefreshTokenDTO

# Relative imports for documentation, responses, and dependencies
from .dependencies import (
    update_admin_user_use_case,
    list_admin_users_use_case,
    delete_admin_user_use_case,
    login_use_case,
    change_password_use_case,
    change_role_use_case,
    activate_user_use_case,
    deactivate_user_use_case,
    restore_user_use_case,
    permanent_delete_user_use_case,
    bulk_create_users_use_case,
    revoke_sessions_use_case,
    generate_reset_link_use_case,
    send_org_user_password_reset_use_case,
    reset_password_use_case,
    get_admin_by_id_use_case,
    create_admin_user_use_case,
    get_settings_dependency,
    get_hybrid_auth_service,
)

router = APIRouter(
    prefix="/admin-users",
)


@router.post(
    "",
    response_model=AdminResponseDTO,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RequireSuperAdmin)],
    summary="Create Admin User",
    description="""Create a new admin user account.

**Authentication Required**
**Required Role:** Superadmin

**Request Body:**
- `name`: Full name of the admin user (required)
- `email`: Email address - must be unique (required)
- `username`: Username - must be unique (required)
- `password`: Password - will be securely hashed (required)
- `role`: Admin role - `admin` or `superadmin` (default: `admin`)
- `is_active`: Account status (default: `true`)

**Example:**
```json
{
  "name": "John Doe",
  "email": "john.doe@example.com",
  "username": "johndoe",
  "password": "SecurePass#123",
  "role": "admin",
  "is_active": true
}
```
    """,
    operation_id="create_admin_user",
)
async def create_admin_user(
    payload: CreateAdminDTO,
    use_case=Depends(create_admin_user_use_case),
    current_user=Depends(RequireSuperAdmin),
) -> AdminResponseDTO:
    """Create a new admin user account."""
    # Auth and role enforcement handled by RequireSuperAdmin dependency
    return await use_case.execute(payload, created_by=current_user)


@router.get(
    "",
    response_model=AdminListResponseDTO,
    dependencies=[Depends(RequireAdmin)],
    summary="List Admin Users",
    description="""List all admin users with filtering, search, and pagination.

**Authentication Required**
**Required Role:** Admin or Superadmin

**Query Parameters:**
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)
- `search`: Search across name, email, username
- `email`: Filter by exact email
- `username`: Filter by exact username
- `role`: Filter by role (`admin` or `superadmin`)
- `is_active`: Filter by active status
- `created_after`: Filter by creation date
- `sort_by`: Sort field (default: `created_at`)
- `sort_order`: Sort order - `asc` or `desc` (default: `desc`)
- `include_inactive`: Include inactive users (default: `false`)

**Example:**
```
GET /api/v1/admin-users?page=1&page_size=20&role=admin&is_active=true
```
    """,
    operation_id="list_admin_users",
)
async def list_admin_users(
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    email: Optional[str] = None,
    username: Optional[str] = None,
    role: Optional[AdminRoleEnum] = None,
    is_active: Optional[bool] = None,
    created_after: Optional[datetime] = None,
    sort_by: SortField = SortField.CREATED_AT,
    sort_order: SortOrder = SortOrder.DESC,
    include_inactive: bool = False,
    use_case=Depends(list_admin_users_use_case),
) -> AdminListResponseDTO:
    """
    List admin users with optional filtering and pagination.

    - **page**: Page number (default: 1)
    - **per_page**: Items per page (default: 10, max: 100)
    - **search**: Optional search term
    - **is_active**: Filter by active status
    - **role**: Filter by role
    - **sort_by**: Field to sort by
    - **sort_order**: Sort order (asc/desc)
    """
    # Auth is enforced by RequireAdmin dependency
    # current_user is available if needed via require_authenticated()

    # Create DTO from query parameters
    payload = ListAdminUserDTO(
        page=page,
        page_size=page_size,
        search=search,
        email=email,
        username=username,
        role=role,
        is_active=is_active,
        created_after=created_after,
        sort_by=sort_by,
        sort_order=sort_order,
        include_inactive=include_inactive,
    )
    return await use_case.execute(payload)


from .auth_utils import get_login_credentials


@router.post(
    "/auth/login",
    response_model=AdminLoginResponseDTO,
    summary="Admin User Login",
    description="""Authenticate an admin user and return access tokens.

    **Request Body (JSON):**
- `username`: Email or username
- `password`: User password

**Returns:**
- Access token (JWT)
- Refresh token
- User profile

**Example:**
```json
{
  "username": "admin@example.com",
  "password": "SecurePassword123!"
}
```
    """,
    operation_id="admin_login",
)
async def login(
    response: Response,
    request: Request,
    login_request: LoginAdminDTO,
    use_case=Depends(login_use_case),
    settings=Depends(get_settings_dependency),
    hybrid_auth=Depends(get_hybrid_auth_service),
) -> AdminLoginResponseDTO:
    """Authenticate an admin user."""
    # Execute use case without response object
    result = await use_case.execute(login_request)

    # Handle hybrid auth cookies if enabled
    if settings.ENABLE_HYBRID_AUTH:
        csrf_token = None
        if settings.ENABLE_CSRF_PROTECTION:
            # Generate or reuse CSRF token
            csrf_token = hybrid_auth.generate_csrf_token()

            # Set CSRF cookie
            response.set_cookie(
                key=settings.CSRF_COOKIE_NAME,
                value=csrf_token,
                secure=True,
                httponly=True,  # Usually False for CSRF if JS needs it, but sticking to safe defaults or existing logic
                samesite="strict",
            )

        # Set access token cookie
        response.set_cookie(
            key=settings.COOKIE_ACCESS_TOKEN_NAME,
            value=result.access_token,
            max_age=settings.COOKIE_MAX_AGE_ACCESS,
            secure=settings.COOKIE_SECURE,
            httponly=settings.COOKIE_HTTPONLY,
            samesite=settings.COOKIE_SAMESITE,
        )

        # Set refresh token cookie
        response.set_cookie(
            key=settings.COOKIE_REFRESH_TOKEN_NAME,
            value=result.refresh_token,
            max_age=settings.COOKIE_MAX_AGE_REFRESH,
            secure=settings.COOKIE_SECURE,
            httponly=settings.COOKIE_HTTPONLY,
            samesite=settings.COOKIE_SAMESITE,
        )

    return result


@router.post(
    "/auth/token",
    response_model=dict,
    responses={
        200: {
            "description": "Successful authentication",
            "content": {
                "application/json": {
                    "example": {
                        "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...",
                        "token_type": "bearer",
                        "expires_in": 900,
                        "refresh_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...",
                    }
                }
            },
        },
        401: {"description": "Invalid credentials"},
    },
    summary="OAuth2 Token Endpoint",
    description="""OAuth2-compatible token endpoint for Swagger UI authorization.

**This endpoint is specifically for Swagger UI's "Authorize" button.**

For API clients, use `/auth/login` instead which returns full user profile.

**Form Parameters:**
- `grant_type`: Must be "password"
- `username`: Email or username
- `password`: User password

**Returns:**
- `access_token`: JWT access token
- `token_type`: Always "bearer"
- `expires_in`: Token expiration in seconds
- `refresh_token`: JWT refresh token
    """,
    operation_id="oauth2_token",
    include_in_schema=True,
)
async def oauth2_token(
    response: Response,
    request: Request,
    login_request: LoginAdminDTO = Depends(get_login_credentials),
    use_case=Depends(login_use_case),
    settings=Depends(get_settings_dependency),
    hybrid_auth=Depends(get_hybrid_auth_service),
) -> dict:
    """OAuth2-compatible token endpoint for Swagger UI."""
    # Execute the same login logic
    result = await use_case.execute(login_request)

    # Handle hybrid auth cookies if enabled
    if settings.ENABLE_HYBRID_AUTH:
        csrf_token = None
        if settings.ENABLE_CSRF_PROTECTION:
            csrf_token = hybrid_auth.generate_csrf_token()
            response.set_cookie(
                key=settings.CSRF_COOKIE_NAME,
                value=csrf_token,
                secure=True,
                httponly=True,
                samesite="strict",
            )

        response.set_cookie(
            key=settings.COOKIE_ACCESS_TOKEN_NAME,
            value=result.access_token,
            max_age=settings.COOKIE_MAX_AGE_ACCESS,
            secure=settings.COOKIE_SECURE,
            httponly=settings.COOKIE_HTTPONLY,
            samesite=settings.COOKIE_SAMESITE,
        )

        response.set_cookie(
            key=settings.COOKIE_REFRESH_TOKEN_NAME,
            value=result.refresh_token,
            max_age=settings.COOKIE_MAX_AGE_REFRESH,
            secure=settings.COOKIE_SECURE,
            httponly=settings.COOKIE_HTTPONLY,
            samesite=settings.COOKIE_SAMESITE,
        )

    # Add CORS headers for Swagger UI
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Credentials"] = "true"

    # Return OAuth2-compatible response
    return {
        "access_token": result.access_token,
        "token_type": "bearer",
        "expires_in": settings.JWT_ACCESS_TOKEN_EXPIRE_SECONDS,
        "refresh_token": result.refresh_token,
    }


@router.post(
    "/auth/refresh",
    response_model=AdminLoginResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Refresh Access Token",
    description="""Get a new access token using a valid refresh token.

**Public Endpoint** - No authentication required (uses refresh token).

**Request Body:**
- `refresh_token`: Valid refresh token

**Returns:**
- New access token
- New refresh token (rotational)
- User profile

**Example:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```
    """,
    operation_id="refresh_token",
)
async def refresh_token(
    payload: RefreshTokenDTO,
    use_case=Depends(login_use_case),
) -> AdminLoginResponseDTO:
    """Refresh an access token using a refresh token."""
    # The login_use_case handles both login and refresh token functionality
    # based on the payload type
    return await use_case.execute(payload)


@router.post(
    "/auth/forgot-password",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Forgot Password",
    description="""Request a password reset link for an admin user account.

**Public Endpoint** - No authentication required.

**Request Body:**
- `email`: Email address of the admin account

**Behavior:**
- Sends a password reset email if the account exists
- For security, always returns success even if email doesn't exist
- Reset link expires after configured time period

**Example:**
```json
{
  "email": "admin@example.com"
}
```
    """,
    operation_id="request_admin_password_reset",
)
async def forgot_password(
    payload: RequestPasswordResetDTO,
    request: Request = None,
    use_case=Depends(_provide_use_case("request_password_reset")),
    settings: Settings = Depends(get_settings_dependency),
) -> dict:
    """
    Request a password reset link.

    - **email**: Email address of the admin account

    For security, this endpoint always returns success even if the email doesn't exist.
    """
    # Build reset base URL from settings
    reset_base_url = f"{settings.FRONTEND_URL}{ADMIN_PASSWORD_RESET_PATH}"

    # payload already validated by Pydantic
    # Update context info (ip/user_agent) from request
    payload.ip_address = request.client.host if request.client else None
    payload.user_agent = request.headers.get("user-agent")

    result = await use_case.execute(payload, reset_base_url=reset_base_url)

    return result


@router.post(
    "/auth/reset-password",
    response_model=AdminResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Reset Password",
    description="""Reset password using a token received via email.

**Public Endpoint** - No authentication required.

**Request Body:**
- `token`: Valid reset token
- `new_password`: New password (min 8 chars, mixed case/numbers)

**Returns:**
- Updated user profile

**Example:**
```json
{
  "token": "reset_token_123",
  "new_password": "NewSecurePassword123!"
}
```
    """,
    operation_id="reset_password",
)
async def reset_password_endpoint(
    payload: ResetPasswordDTO,
    request: Request = None,
    use_case=Depends(reset_password_use_case),
) -> AdminResponseDTO:
    """Reset password using a reset token."""
    # Add IP and user agent context
    payload.ip_address = request.client.host if request and request.client else None
    payload.user_agent = request.headers.get("user-agent") if request else None

    result = await use_case.execute(payload)
    return result


@router.post(
    "/auth/logout",
    status_code=status.HTTP_200_OK,
    summary="Admin Logout",
    description="""Logout the current admin user.

**Authentication Optional** - Works with or without authentication.

**Behavior:**
- Clears authentication cookies (if hybrid auth enabled)
- In a stateless JWT system, client must discard the token
- Safe to call even if not authenticated

**Example:**
```
POST /api/v1/admin-users/auth/logout
```
    """,
    operation_id="admin_logout",
)
async def logout(
    request: Request,
):
    """Logout the current admin user."""
    # Get current user from request state (populated by AuthContextMiddleware)
    current_user = getattr(request.state, "current_user", None)

    if current_user:
        # In a JWT-based system, logout is primarily client-side
        # The token should be removed from client storage
        # Optionally, add the token to a blacklist here
        logger.info(f"Admin user logged out: {current_user.id}")

    return {
        "message": "Successfully logged out",
        "success": True,
    }


@router.post(
    "/change-password",
    response_model=AdminResponseDTO,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RequireAuthenticated)],
    summary="Change Password",
    description="""Change the current authenticated admin user's password.

**Authentication Required**

**Request Body:**
- `current_password`: Current password for verification
- `new_password`: New password (min 8 chars, mixed case/numbers)
- `confirm_password`: Must match new_password

**Example:**
```json
{
  "current_password": "OldPassword123!",
  "new_password": "NewPassword123!",
  "confirm_password": "NewPassword123!"
}
```
    """,
    operation_id="change_password",
)
async def change_password(
    payload: ChangePasswordDTO,
    use_case=Depends(change_password_use_case),
) -> AdminResponseDTO:
    """Change the current admin user's password."""
    current_user = require_authenticated()

    try:
        result = await use_case.execute(
            admin_id=int(current_user.id),
            payload=payload,
            current_admin=current_user,
        )
        return result
    except ValueError as e:
        logger.warning(f"Password change failed for admin {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except PermissionError as e:
        logger.warning(f"Permission denied for password change: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )


@router.get(
    "/me", response_model=AdminResponseDTO, dependencies=[Depends(RequireAdmin)]
)
async def get_current_admin_user_me(
    get_use_case=Depends(get_admin_by_id_use_case),
) -> AdminResponseDTO:
    # Get current admin user profile
    # Auth is enforced by RequireAdmin dependency
    current_user_context = require_authenticated()

    # Fetch full user entity to satisfy response model
    user = await get_use_case.execute(int(current_user_context.sub))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return AdminResponseDTO.model_validate(user, from_attributes=True)


@router.put(
    "/me", response_model=AdminResponseDTO, dependencies=[Depends(RequireAdmin)]
)
async def update_current_admin_profile(
    payload: UpdateAdminDTO,
    use_case=Depends(update_admin_user_use_case),
) -> AdminResponseDTO:
    # Update current admin user profile
    # Auth is enforced by RequireAdmin dependency
    current_user = require_authenticated()

    try:
        result = await use_case.execute(
            admin_id=int(current_user.id),
            dto=payload,
            updated_by=current_user,
        )
        return result
    except ValueError as e:
        logger.warning(f"Profile update failed for admin {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get(
    "/{admin_id}", response_model=AdminResponseDTO, dependencies=[Depends(RequireAdmin)]
)
async def get_admin_by_id(
    admin_id: int, use_case=Depends(get_admin_by_id_use_case)
) -> AdminResponseDTO:
    """Get details of a specific admin user by ID."""
    # Auth is enforced by RequireAdmin dependency
    require_authenticated()
    return await use_case.execute(admin_id)


@router.put(
    "/{admin_id}", response_model=AdminResponseDTO, dependencies=[Depends(RequireAdmin)]
)
@router.patch(
    "/{admin_id}", response_model=AdminResponseDTO, dependencies=[Depends(RequireAdmin)]
)
async def update_admin_user(
    admin_id: int,
    payload: UpdateAdminDTO,
    use_case=Depends(update_admin_user_use_case),
    get_admin_use_case=Depends(get_admin_by_id_use_case),
) -> AdminResponseDTO:
    """Update an existing admin user's basic information."""
    # Auth is enforced by RequireAdmin dependency
    current_user = require_authenticated()

    # Security check: Regular admins cannot modify superadmin accounts
    if current_user.role != AdminRoleEnum.SUPERADMIN:
        # Get the target admin to check if they're a superadmin
        target_admin = await get_admin_use_case.execute(admin_id)

        if target_admin and target_admin.role == AdminRoleEnum.SUPERADMIN:
            logger.warning(
                f"Admin {current_user.id} attempted to modify superadmin {admin_id} - access denied"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Regular admins cannot modify superadmin accounts",
            )

    return await use_case.execute(admin_id, payload, updated_by=current_user)


@router.patch(
    "/{admin_id}/change-role",
    response_model=AdminResponseDTO,
    dependencies=[Depends(RequireSuperAdmin)],
)
async def change_role(
    admin_id: int,
    payload: ChangeRoleDTO,
    use_case=Depends(change_role_use_case),
):
    """Change an admin user's role."""
    # Auth is enforced by RequireSuperAdmin dependency
    current_user = require_authenticated()

    if admin_id == int(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Cannot change your own role"
        )

    return await use_case.execute(
        admin_id=admin_id, payload=payload, current_admin=current_user
    )


@router.patch(
    "/{admin_id}/activate",
    response_model=AdminResponseDTO,
    dependencies=[Depends(RequireAdmin)],
)
async def activate_user(
    admin_id: int,
    payload: ActivateUserDTO,
    use_case=Depends(activate_user_use_case),
    get_admin_use_case=Depends(get_admin_by_id_use_case),
) -> AdminResponseDTO:
    """Activate an admin user account."""
    # Auth is enforced by RequireAdmin dependency
    current_user = require_authenticated()

    # Security check: Regular admins cannot modify superadmin accounts
    if current_user.role != AdminRoleEnum.SUPERADMIN:
        # Get the target admin to check if they're a superadmin
        target_admin = await get_admin_use_case.execute(admin_id)

        if target_admin and target_admin.role == AdminRoleEnum.SUPERADMIN:
            logger.warning(
                f"Admin {current_user.id} attempted to activate superadmin {admin_id} - access denied"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Regular admins cannot modify superadmin accounts",
            )

    # Prevent self-activation
    if admin_id == int(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot activate your own account",
        )

    return await use_case.execute(admin_id, payload, current_admin=current_user)


@router.patch(
    "/{admin_id}/restore",
    response_model=AdminResponseDTO,
    dependencies=[Depends(RequireAdmin)],
)
async def restore_user(
    admin_id: int,
    use_case=Depends(restore_user_use_case),
    get_admin_use_case=Depends(get_admin_by_id_use_case),
) -> AdminResponseDTO:
    """Restore a soft-deleted admin user account."""
    # Auth is enforced by RequireAdmin dependency
    current_user = require_authenticated()

    # Security check: Regular admins cannot modify superadmin accounts
    if current_user.role != AdminRoleEnum.SUPERADMIN:
        # Get the target admin to check if they're a superadmin
        target_admin = await get_admin_use_case.execute(admin_id)

        if target_admin and target_admin.role == AdminRoleEnum.SUPERADMIN:
            logger.warning(
                f"Admin {current_user.id} attempted to restore superadmin {admin_id} - access denied"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Regular admins cannot modify superadmin accounts",
            )

    # Prevent self-restore
    if admin_id == int(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot restore your own account",
        )

    restored_admin = await use_case.execute(admin_id, current_admin=current_user)
    return AdminResponseDTO.model_validate(restored_admin, from_attributes=True)


@router.patch(
    "/{admin_id}/deactivate",
    response_model=AdminResponseDTO,
    dependencies=[Depends(RequireAdmin)],
)
async def deactivate_user(
    admin_id: int,
    payload: DeactivateUserDTO,
    use_case=Depends(deactivate_user_use_case),
    get_admin_use_case=Depends(get_admin_by_id_use_case),
) -> AdminResponseDTO:
    """Deactivate an admin user account."""
    # Auth is enforced by RequireAdmin dependency
    current_user = require_authenticated()

    # Security check: Regular admins cannot modify superadmin accounts
    if current_user.role != AdminRoleEnum.SUPERADMIN:
        # Get the target admin to check if they're a superadmin
        target_admin = await get_admin_use_case.execute(admin_id)

        if target_admin and target_admin.role == AdminRoleEnum.SUPERADMIN:
            logger.warning(
                f"Admin {current_user.id} attempted to deactivate superadmin {admin_id} - access denied"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Regular admins cannot modify superadmin accounts",
            )

    # Prevent self-deactivation
    if admin_id == int(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot deactivate your own account",
        )

    return await use_case.execute(admin_id, payload, current_admin=current_user)


@router.delete(
    "/{admin_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(RequireAdmin)],
)
async def delete_admin_user(
    admin_id: int,
    use_case=Depends(delete_admin_user_use_case),
    get_admin_use_case=Depends(get_admin_by_id_use_case),
):
    """Soft delete an admin user."""
    # Auth is enforced by RequireAdmin dependency
    current_user = require_authenticated()

    # Prevent self-deletion
    if admin_id == int(current_user.id):
        logger.warning(
            f"Admin {current_user.id} attempted to delete their own account - access denied"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete your own account",
        )

    # Security check: Regular admins cannot delete superadmin accounts
    if current_user.role != AdminRoleEnum.SUPERADMIN:
        # Get the target admin to check if they're a superadmin
        target_admin = await get_admin_use_case.execute(admin_id)

        if target_admin and target_admin.role == AdminRoleEnum.SUPERADMIN:
            logger.warning(
                f"Admin {current_user.id} attempted to delete superadmin {admin_id} - access denied"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Regular admins cannot delete superadmin accounts",
            )

    await use_case.execute(admin_id, deleted_by=current_user)
    return None


@router.delete(
    "/{admin_id}/permanent",
    response_model=PermanentDeleteResponseDTO,
    dependencies=[Depends(RequireAdmin)],
)
async def permanent_delete_user(
    admin_id: int,
    payload: PermanentlyDeleteUserDTO,
    use_case=Depends(permanent_delete_user_use_case),
    get_admin_use_case=Depends(get_admin_by_id_use_case),
):
    """Permanently delete an admin user from the system."""
    # Auth is enforced by RequireAdmin dependency
    current_user = require_authenticated()

    # Prevent self-deletion
    if admin_id == int(current_user.id):
        logger.warning(
            f"Admin {current_user.id} attempted to permanently delete their own account - access denied"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot permanently delete your own account",
        )

    # Security check: Regular admins cannot delete superadmin accounts
    if current_user.role != AdminRoleEnum.SUPERADMIN:
        # Get the target admin to check if they're a superadmin
        target_admin = await get_admin_use_case.execute(admin_id)

        if target_admin and target_admin.role == AdminRoleEnum.SUPERADMIN:
            logger.warning(
                f"Admin {current_user.id} attempted to permanently delete superadmin {admin_id} - access denied"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Regular admins cannot delete superadmin accounts",
            )

    # The deleted_by information is passed to the use case through current_admin parameter
    result = await use_case.execute(admin_id, payload, current_admin=current_user)
    return result


@router.get(
    "/org-users/{user_id}/role",
    response_model=UserRoleResponseDTO,
    dependencies=[Depends(RequireAdmin)],
)
async def get_org_user_role(
    user_id: int,
    use_case=Depends(
        _provide_use_case(
            "get_user_role_use_case", container_attribute="org_users_container"
        )
    ),
):
    # Auth is enforced by RequireAdmin dependency
    require_authenticated()
    return await use_case.execute(user_id)


@router.patch(
    "/org-users/{user_id}/role",
    response_model=UserRoleResponseDTO,
    dependencies=[Depends(RequireAdmin)],
)
async def update_org_user_role(
    user_id: int,
    payload: ChangeRoleDTO,
    use_case=Depends(
        _provide_use_case(
            "set_user_role_use_case", container_attribute="org_users_container"
        )
    ),
):
    # Auth is enforced by RequireAdmin dependency
    require_authenticated()
    return await use_case.execute(user_id, payload)


@router.post(
    "/bulk-create",
    response_model=BulkCreateResultDTO,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RequireSuperAdmin)],
)
async def bulk_create_users(
    payload: BulkCreateUsersDTO,
    use_case=Depends(bulk_create_users_use_case),
) -> BulkCreateResultDTO:
    """Create multiple admin users in bulk."""
    # Auth is enforced by RequireSuperAdmin dependency
    current_user = require_authenticated()
    return await use_case.execute(payload.users, current_admin=current_user)


@router.post(
    "/{admin_id}/revoke-sessions",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(RequireAdmin)],
)
async def revoke_sessions(
    admin_id: int,
    payload: RevokeAllSessionsDTO,
    use_case=Depends(revoke_sessions_use_case),
):
    """Revoke all active sessions for an admin user."""
    # Auth is enforced by RequireAdmin dependency
    current_user = require_authenticated()
    await use_case.execute(admin_id, payload, current_admin=current_user)
    return None


@router.post(
    "/{admin_id}/generate-reset-link",
    response_model=dict,
    dependencies=[Depends(RequireSuperAdmin)],
)
async def generate_reset_link(
    admin_id: int,
    payload: GeneratePasswordResetLinkDTO,
    use_case=Depends(generate_reset_link_use_case),
    get_admin_use_case=Depends(get_admin_by_id_use_case),
):
    """Generate a password reset link for an admin user."""
    # Auth is enforced by RequireSuperAdmin dependency
    current_user = require_authenticated()

    # Get admin by ID to get their email
    admin = await get_admin_use_case.execute(admin_id)

    if not admin:
        raise HTTPException(status_code=404, detail="Admin user not found")

    return await use_case.execute(email=admin.email, payload=payload)


@router.post(
    "/org-users/send-password-reset",
    response_model=dict,
    dependencies=[Depends(RequireSuperAdmin)],
    summary="Send Password Reset Invitation to Org User",
    description="""Send a password reset invitation email to an organization user.
    
**Super Admin Only**

This endpoint allows super admins to:
- Send password reset invitations to org users
- Force password resets for security/compliance
- Handle password expiration (30-day cycle)

**Request Body:**
- `email`: Email address of the org user (required)
- `organization_id`: Optional organization ID to filter users

**Response:**
- Success message with user details
- Reset URL (only in DEBUG mode)

**Example:**
```json
{
  "email": "user@example.com",
  "organization_id": 123
}
```
    """,
    operation_id="send_org_user_password_reset",
)
async def send_org_user_password_reset(
    payload: SendOrgUserPasswordResetDTO,
    use_case=Depends(send_org_user_password_reset_use_case),
):
    """Send password reset invitation to an org user (super admin only)."""
    current_user = require_authenticated()
    
    from app.domain.shared.value_objects.email import Email
    
    try:
        result = await use_case.execute(
            email=Email(payload.email),
            organization_id=payload.organization_id,
            actor_id=current_user.id,
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        error_msg = str(e)
        logger.error("Error sending password reset to org user: %s", error_msg, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send password reset invitation",
        )
