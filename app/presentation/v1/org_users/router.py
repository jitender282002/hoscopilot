# from __future__ import annotations

from datetime import datetime
from typing import List, Optional, TYPE_CHECKING

from fastapi import APIRouter, Depends, HTTPException, status, Query, Response, Request, UploadFile, File
from loguru import logger

if TYPE_CHECKING:
    from .types import (
        UpdateOrgUserRequest,
        ActivateOrgUserDTO,
        DeactivateOrgUserDTO,
        LoginOrgUserDTO,
        ChangeOrgUserPasswordDTO,
        RequestPasswordResetDTO,
        ResetPasswordDTO,
        CreateInvitationDTO,
        VerifyInvitationDTO,
        AcceptInvitationDTO,
        InvitationResponseDTO,
        VerifyInvitationResponseDTO,
        AcceptInvitationResponseDTO,
        OrgUserResponseDTO,
        ChangePasswordResponseDTO,
        OrgUserLoginResponseSchema,
        LogoutResponseSchema,
    )
    from app.domain.enums import (
        OrgUserRoleEnum,
        OrgUserPermissionEnum,
        OrgUserStatusEnum,
    )

# Import actual types for runtime
from app.application.org_users.dto.request import (
    LoginOrgUserDTO,
    ChangeOrgUserPasswordDTO,
    RequestPasswordResetDTO,
    ResetPasswordDTO,
    UpdateOrgUserRequest,
    ActivateOrgUserDTO,
    DeactivateOrgUserDTO,
)
from app.application.org_users.dto.request.list import (
    ListOrgUserDTO,
    SortField,
    SortOrder,
)
from app.application.org_users.dto.request.invite import (
    CreateInvitationDTO,
    VerifyInvitationDTO,
    AcceptInvitationDTO,
)
from app.application.org_users.dto.response.invite_response import (
    InvitationResponseDTO,
    VerifyInvitationResponseDTO,
    AcceptInvitationResponseDTO,
)
from app.application.org_users.dto.response.org_user_response import OrgUserResponseDTO
from app.application.org_users.dto.response.org_user_response import (
    ChangePasswordResponseDTO,
    PasswordResetResponseDTO,
)
from app.application.org_users.dto.response.org_user_with_organization_response import (
    OrgUserWithOrganizationResponseDTO,
)
from app.application.org_users.dto.response.org_user_list_response import (
    OrgUserListResponseDTO,
)
from app.domain.enums import (
    OrgUserRoleEnum,
    OrgUserPermissionEnum,
    OrgUserStatusEnum,
)
from app.domain.org_users.exceptions import (
    OrgUserAlreadyExistsError,
    OrgUserNotFoundError,
    OrgUserInactiveError,
    InvalidOrgUserCredentialsError,
)
from app.domain.organizations.exceptions import OrganizationNotFoundError
from app.application.org_users.use_cases.reinvite_user import (
    InvitationNotFoundError,
    InvitationCannotBeReinvitedError,
)
from app.presentation.v1.schemas.auth_schemas import (
    OrgUserLoginResponseSchema,
    LogoutResponseSchema,
)
from app.presentation.v1.organizations.dependencies import (
    get_organization_by_id_use_case,
)

# Relative imports for documentation, responses, and dependencies
from .dependencies import (
    login_use_case,
    get_org_user_by_id_use_case,
    list_org_users_use_case,
    update_org_user_use_case,
    delete_org_user_use_case,
    restore_org_user_use_case,
    activate_org_user_use_case,
    deactivate_org_user_use_case,
    request_password_reset_use_case,
    reset_password_use_case,
    change_password_use_case,
    create_invitation_use_case,
    verify_invitation_use_case,
    accept_invitation_use_case,
    reinvite_user_use_case,
    list_invitations_use_case,
    get_current_active_org_user,
    get_settings_dependency,
    get_hybrid_auth_service,
)

# Use case imports are handled through dependencies.py - no direct imports needed
from app.core.auth import CurrentUser, get_current_user_for_audit
from app.core.constants import ORG_USER_PASSWORD_RESET_PATH
from app.core.middleware.rbac import (
    RequireAuthenticated,
    RequireAdmin,
)
from app.application.org_users.mappers import map_entity_to_response

router = APIRouter(prefix="/org-users", tags=[" Org Users"])


@router.post(
    "/auth/login",
    response_model=OrgUserLoginResponseSchema,
    operation_id="org_user_login",
)
async def login(
    payload: LoginOrgUserDTO,
    request: Request,
    response: Response,
    organization_id: Optional[int] = Query(None, description="Organization ID"),
    use_case=Depends(login_use_case),
    settings=Depends(get_settings_dependency),
    hybrid_auth=Depends(get_hybrid_auth_service),
) -> dict:
    """Authenticate an org user."""
    try:
        # Execute use case without response object
        result = await use_case.execute(payload, organization_id)

        # Handle hybrid auth cookies if enabled
        if settings.ENABLE_HYBRID_AUTH:
            csrf_token = None
            if settings.ENABLE_CSRF_PROTECTION:
                csrf_token = hybrid_auth.generate_csrf_token()

            hybrid_auth.set_auth_cookies(
                response=response,
                access_token=result["access_token"],
                refresh_token=result["refresh_token"],
                csrf_token=csrf_token,
            )

        return result
    except (
        OrgUserNotFoundError,
        OrgUserInactiveError,
        InvalidOrgUserCredentialsError,
    ) as e:
        # Re-raise as is, the global handler will format it correctly using e.detail which is already a dict
        raise e


@router.post(
    "/auth/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout User",
    description="""Logout the current organization user.

**Authentication Optional** - Works with or without authentication.

**Behavior:**
- Clears authentication cookies (if hybrid auth enabled)
- Client should discard tokens
- Safe to call even if not authenticated

**Example:**
```
POST /api/v1/org-users/auth/logout
```
    """,
    operation_id="logout_org_user",
    response_model=LogoutResponseSchema,
)
async def logout(
    response: Response,
    settings=Depends(get_settings_dependency),
    hybrid_auth=Depends(get_hybrid_auth_service),
):
    """Logout user by clearing authentication cookies."""
    if settings.ENABLE_HYBRID_AUTH:
        hybrid_auth.clear_auth_cookies(response)

    return {"message": "Logged out successfully"}


@router.get(
    "/me",
    response_model=OrgUserWithOrganizationResponseDTO,
    dependencies=[Depends(RequireAuthenticated)],
    summary="Get Current User Profile",
    description="""Get the authenticated organization user's profile with organization information.

**Authentication Required**

**Returns:**
- Complete user profile (name, email, role, etc.)
- Organization information (company name, customer ID, number of employees, EHR status)

**Example:**
```
GET /api/v1/org-users/me
```
    """,
    operation_id="get_current_org_user_profile",
)
async def get_current_org_user_me(
    current_user=Depends(get_current_active_org_user),
    get_org_use_case=Depends(get_organization_by_id_use_case),
):
    """Get the current authenticated organization user's profile with organization data."""
    from app.application.org_users.dto.response.org_user_with_organization_response import (
        OrgUserWithOrganizationResponseDTO,
        OrganizationInfoDTO,
    )
    
    # Get user data
    user_data = map_entity_to_response(current_user)
    
    # Get organization data if organization_id exists
    organization_info = None
    if current_user.organization_id:
        try:
            org = await get_org_use_case.execute(current_user.organization_id)
            
            # Check EHR integration status
            ehr_status = None
            try:
                # Check if organization has EHR integrations loaded
                # If not, we'll skip EHR status check
                # The organization entity might have ehr_integrations if loaded via relationship
                # For now, we'll set it to None and can enhance later if needed
                # EHR status can be determined by checking if there are active connected integrations
                ehr_status = None  # Will be enhanced if EHR repository is accessible
            except Exception as e:
                logger.warning(f"Could not fetch EHR integration status: {e}")
                # Continue without EHR status
            
            organization_info = OrganizationInfoDTO(
                id=org.id,
                name=org.name,
                customer_id=org.external_ref,
                number_of_employees=org.user_count,
                ehr_status=ehr_status,
                status=org.status,
                is_active=org.is_active,
            )
        except Exception as e:
            logger.warning(f"Could not fetch organization data: {e}")
            # Continue without organization info
    
    # Build response with organization data
    return OrgUserWithOrganizationResponseDTO(
        id=user_data.id,
        name=user_data.name,
        email=user_data.email,
        username=user_data.username,
        role=user_data.role,
        permissions=user_data.permissions,
        status=user_data.status,
        is_active=user_data.is_active,
        organization_id=user_data.organization_id,
        created_at=user_data.created_at,
        updated_at=user_data.updated_at,
        last_login_at=user_data.last_login_at,
        profile_photo_url=user_data.profile_photo_url,
        organization=organization_info,
    )


@router.put(
    "/me",
    response_model=OrgUserResponseDTO,
    dependencies=[Depends(RequireAuthenticated)],
    summary="Update Current User Profile",
    description="""Update the current authenticated user's profile.

**Authentication Required**

**Request Body:**
- `name`: New full name (optional)
- `username`: New username (optional)
- `email`: New email (optional)

**Notes:**
- Password change should use dedicated endpoint
- Role/Status cannot be changed here

**Example:**
```json
{
  "name": "Updated Name"
}
```
    """,
    operation_id="update_current_org_user_profile",
)
@router.patch(
    "/me",
    response_model=OrgUserResponseDTO,
    dependencies=[Depends(RequireAuthenticated)],
    summary="Update Current User Profile (Partial)",
    description="Update the current authenticated user's profile.",
    operation_id="update_current_org_user_profile_patch",
)
async def update_current_org_user_profile(
    payload: UpdateOrgUserRequest,
    current_user=Depends(get_current_active_org_user),
    update_use_case=Depends(update_org_user_use_case),
) -> OrgUserResponseDTO:
    """Update the current authenticated organization user's profile."""
    try:
        user = await update_use_case.execute(
            current_user.id, payload, actor_id=current_user.id
        )
        return OrgUserResponseDTO.model_validate(
            map_entity_to_response(user), from_attributes=True
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except OrgUserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )


@router.post(
    "/me/profile-photo",
    response_model=OrgUserResponseDTO,
    dependencies=[Depends(RequireAuthenticated)],
    summary="Upload Profile Photo",
    description="""Upload a profile photo for the current authenticated user.

**Authentication Required**

**Request:**
- Multipart form data with `file` field containing the image

**Supported formats:**
- JPEG, PNG, GIF, WebP
- Max file size: 5MB

**Returns:**
- Updated user profile with profile_photo_url

**Example:**
```
POST /api/v1/org-users/me/profile-photo
Content-Type: multipart/form-data

file: [binary image data]
```
    """,
    operation_id="upload_org_user_profile_photo",
)
async def upload_profile_photo(
    file: UploadFile = File(..., description="Profile photo image file"),
    current_user=Depends(get_current_active_org_user),
    update_use_case=Depends(update_org_user_use_case),
    settings=Depends(get_settings_dependency),
) -> OrgUserResponseDTO:
    """Upload profile photo for the current authenticated organization user."""
    from app.infrastructure.storage.s3_service import S3Service
    from app.application.org_users.dto.request.update import UpdateOrgUserRequest
    
    logger.info(f"Profile photo upload request received for user {current_user.id}, filename: {file.filename}, content_type: {file.content_type}")
    
    # Validate file type
    allowed_content_types = ["image/jpeg", "image/jpg", "image/png", "image/gif", "image/webp"]
    if file.content_type not in allowed_content_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed types: {', '.join(allowed_content_types)}"
        )
    
    # Validate file size (5MB max)
    max_size = 5 * 1024 * 1024  # 5MB
    file_content = await file.read()
    if len(file_content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds maximum allowed size of 5MB"
        )
    
    try:
        # Initialize S3 service
        s3_service = S3Service(settings)
        
        # Generate S3 key for the profile photo
        s3_key = s3_service.generate_profile_photo_key(
            user_id=current_user.id,
            filename=file.filename
        )
        
        # Upload to S3
        try:
            photo_url = s3_service.upload_file(
                file_content=file_content,
                key=s3_key,
                content_type=file.content_type,
                metadata={
                    "user_id": str(current_user.id),
                    "organization_id": str(current_user.organization_id),
                    "original_filename": file.filename or "profile-photo",
                }
            )
            logger.info(f"Successfully uploaded profile photo to S3: {photo_url}")
        except Exception as s3_error:
            logger.error(f"Failed to upload to S3: {str(s3_error)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload file to S3: {str(s3_error)}"
            )
        
        # Update user profile with photo URL
        try:
            update_request = UpdateOrgUserRequest(profile_photo_url=photo_url)
            updated_user = await update_use_case.execute(
                current_user.id, update_request, actor_id=current_user.id
            )
            logger.info(f"Successfully updated user profile with photo URL: {photo_url}")
        except Exception as update_error:
            logger.error(f"Failed to update user profile: {str(update_error)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to update user profile: {str(update_error)}"
            )
        
        return OrgUserResponseDTO.model_validate(
            map_entity_to_response(updated_user), from_attributes=True
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error uploading profile photo: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload profile photo: {str(e)}"
        )


@router.post(
    "/auth/change-password",
    response_model=ChangePasswordResponseDTO,
    dependencies=[Depends(RequireAuthenticated)],
    summary="Change Password",
    description="""Change the current user's password.

**Authentication Required**

**Request Body:**
- `current_password`: Current password
- `new_password`: New password (min 8 chars, mixed case/numbers)
- `confirm_password`: Confirm new password

**Example:**
```json
{
  "current_password": "OldPass123!",
  "new_password": "NewPass123!",
  "confirm_password": "NewPass123!"
}
```
    """,
    operation_id="change_org_user_password",
)
async def change_password(
    payload: ChangeOrgUserPasswordDTO,
    current_user=Depends(get_current_active_org_user),
    change_password_use_case=Depends(change_password_use_case),
) -> ChangePasswordResponseDTO:
    """Change the current user's password."""
    try:
        result = await change_password_use_case.execute(current_user.id, payload)
        return result
    except (
        OrgUserNotFoundError,
        OrgUserInactiveError,
        InvalidOrgUserCredentialsError,
    ) as e:
        # Re-raise as is, the global handler will format it correctly
        raise e


@router.post(
    "/auth/forgot-password",
    status_code=status.HTTP_200_OK,
    summary="Forgot Password",
    description="""Request a password reset link.

**Public Endpoint** - No authentication required.

**Request Body:**
- `email`: Email address
- `recaptcha_token`: (Optional) Rate limiting token

**Returns:**
- Success message (always returns success for security)

**Example:**
```json
{
  "email": "user@example.com"
}
```
    """,
    operation_id="request_org_user_password_reset",
    response_model=PasswordResetResponseDTO,
)
async def request_password_reset(
    payload: RequestPasswordResetDTO,
    use_case=Depends(request_password_reset_use_case),
    settings=Depends(get_settings_dependency),
) -> PasswordResetResponseDTO:
    """Request a password reset link for org users."""
    reset_base_url = f"{settings.EFFECTIVE_ORG_FRONTEND_URL}{ORG_USER_PASSWORD_RESET_PATH}"
    return await use_case.execute(payload, reset_base_url)


@router.post(
    "/auth/reset-password",
    status_code=status.HTTP_200_OK,
    summary="Reset Password",
    description="""Reset password using a valid reset token.

**Public Endpoint**

**Request Body:**
- `token`: Reset token from email
- `new_password`: New password
- `confirm_password`: Confirm new password

**Example:**
```json
{
  "token": "reset_token_xyz",
  "new_password": "NewPass123!",
  "confirm_password": "NewPass123!"
}
```
    """,
    operation_id="reset_org_user_password",
    response_model=OrgUserResponseDTO,
)
async def reset_password(
    payload: ResetPasswordDTO,
    use_case=Depends(reset_password_use_case),
) -> OrgUserResponseDTO:
    """Reset password using a valid reset token."""
    return await use_case.execute(payload)


@router.get(
    "/",
    response_model=OrgUserListResponseDTO,
    dependencies=[Depends(RequireAdmin)],
    summary="List Organization Users",
    description="""List organization users with filtering and pagination.

**Authentication Required**
**Required Role:** Admin

**Query Parameters:**
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20)
- `search`: Filter by name/email/username
- `role`: Filter by role
- `status`: Filter by status
- `is_active`: Filter by active status
- `sort_by`: Sort field (`created_at`, `name`, etc.)
- `sort_order`: Sort order (`asc`, `desc`)

**Example:**
```
GET /api/v1/org-users/?page=1&page_size=10&role=user
```
    """,
    operation_id="list_org_users",
)
async def list_org_users(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=200, description="Number of items per page"),
    organization_id: Optional[int] = Query(
        None, description="Filter by organization ID"
    ),
    search: Optional[str] = Query(
        None,
        min_length=2,
        max_length=100,
        description="Search term to filter users by name, email, or username",
    ),
    role: Optional[OrgUserRoleEnum] = Query(None, description="Filter by user role"),
    status: Optional[OrgUserStatusEnum] = Query(
        None, description="Filter by user status"
    ),
    permissions: Optional[List[OrgUserPermissionEnum]] = Query(
        None, description="Filter by user permissions"
    ),
    is_active: Optional[bool] = Query(
        None, description="Filter by active/inactive status"
    ),
    created_after: Optional[datetime] = Query(
        None, description="Filter users created after this datetime"
    ),
    sort_by: SortField = Query(SortField.CREATED_AT, description="Field to sort by"),
    sort_order: SortOrder = Query(SortOrder.DESC, description="Sort order (asc/desc)"),
    include_inactive: bool = Query(
        False, description="Include inactive users in results"
    ),
    list_use_case=Depends(list_org_users_use_case),
    list_invitations_use_case=Depends(list_invitations_use_case),
    current_user: CurrentUser = Depends(get_current_user_for_audit),
    settings=Depends(get_settings_dependency),
) -> OrgUserListResponseDTO:
    """List organization users (including both active users and pending invitations)."""
    # Use current user's organization if none provided (for security)
    if organization_id is None:
        organization_id = (
            int(current_user.organization_id) if current_user.organization_id else None
        )

    if organization_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="organization_id is required"
        )

    # Get org users - always include inactive users to match admin endpoint behavior
    # Fetch all users in batches (max page_size is 200) to combine with invitations
    all_users = []
    total_users = 0
    batch_size = 200  # Maximum allowed page_size
    current_page = 1
    
    # Fetch users in batches until we get all of them
    while True:
        payload = ListOrgUserDTO(
            page=current_page,
            page_size=batch_size,
            search=search,
            organization_id=organization_id,
            role=role,
            status=status,  # Apply status filter to users
            permissions=permissions,
            is_active=is_active,
            created_after=created_after,
            sort_by=sort_by,
            sort_order=sort_order,
            include_inactive=True,  # Always include inactive users to match admin endpoint
        )
        batch_result = await list_use_case.execute(payload)
        all_users.extend(batch_result.items)
        
        # If this is the first batch, get total count
        if current_page == 1:
            total_users = batch_result.meta.total
        
        # If we got fewer items than page_size, we've reached the end
        if len(batch_result.items) < batch_size:
            break
        
        current_page += 1
    
    # Create a mock result object with all users
    from types import SimpleNamespace
    users_result = SimpleNamespace(items=all_users, meta=SimpleNamespace(total=total_users))
    
    # Determine if we should include invitations based on status filter
    # Match admin endpoint logic: include invitations unless status filter excludes them
    should_include_invitations = True
    if status:
        # If status is filtered, only include invitations if status is 'invited' or 'pending'
        status_value = status.value.lower() if hasattr(status, 'value') else str(status).lower()
        if status_value not in ["invited", "pending"]:
            should_include_invitations = False
    
    # Get pending invitations if we should include them
    invitation_users = []
    if should_include_invitations:
        from app.domain.enums import InvitationStatusEnum
        invitations = await list_invitations_use_case.execute(
            organization_id=organization_id,
            base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
        )
        
        # Filter invitations to only pending ones and convert to OrgUserResponseDTO format
        for invitation in invitations:
            # Only include pending invitations
            if invitation.status != InvitationStatusEnum.PENDING.value:
                continue
            
            # Apply filters if specified
            if role and invitation.role != role.value:
                continue
            if search and search.lower() not in invitation.email.lower():
                continue
            
            # Convert invitation to OrgUserResponseDTO format
            invitation_users.append(
                OrgUserResponseDTO(
                    id=invitation.id,
                    name=invitation.email.split("@")[0],  # Generate name from email
                    email=invitation.email,
                    username=invitation.email.split("@")[0],  # Generate username from email
                    role=OrgUserRoleEnum(invitation.role),
                    permissions=invitation.permissions or [],
                    status=OrgUserStatusEnum.INVITED,
                    is_active=False,  # Invitations are not active until accepted
                    organization_id=invitation.organization_id,
                    created_at=datetime.fromisoformat(invitation.created_at.replace("Z", "+00:00")) if isinstance(invitation.created_at, str) else (invitation.created_at if isinstance(invitation.created_at, datetime) else datetime.now()),
                    updated_at=None,
                    last_login_at=None,
                    profile_photo_url=None,
                )
            )
    
    # Combine users and invitations
    # Note: Admin endpoint doesn't apply status filter again after combining
    # Status filter is already applied to users query, and invitations are conditionally included
    all_items = list(users_result.items) + invitation_users
    
    # Sort combined list
    if sort_by == SortField.CREATED_AT:
        reverse = sort_order == SortOrder.DESC
        all_items.sort(key=lambda x: x.created_at or datetime.min, reverse=reverse)
    elif sort_by == SortField.NAME:
        reverse = sort_order == SortOrder.DESC
        all_items.sort(key=lambda x: (x.name or x.email or "").lower(), reverse=reverse)
    
    # Apply pagination
    total = len(all_items)
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    paginated_items = all_items[start_idx:end_idx]
    
    # Calculate pagination metadata
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0
    has_next = page < total_pages
    has_previous = page > 1
    
    from app.application.org_users.dto.response.org_user_list_response import (
        PaginationMetadata,
    )
    
    return OrgUserListResponseDTO(
        items=paginated_items,
        meta=PaginationMetadata(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=has_next,
            has_previous=has_previous,
        ),
    )


# ==================== INVITATION ENDPOINTS ====================


@router.get(
    "/invitations",
    response_model=List[InvitationResponseDTO],
    dependencies=[Depends(RequireAdmin)],
    summary="List Organization Invitations",
    description="""Get all pending invitations for the current organization.

**Authentication Required**
**Required Role:** Admin

**Returns:**
- List of active invitations
- Expiration details
- Roles/Permissions

**Example:**
```
GET /api/v1/org-users/invitations
```
    """,
    operation_id="list_invitations",
)
async def list_invitations(
    organization_id: Optional[int] = Query(
        None,
        description="Organization ID (required for admin users, optional for org users)",
    ),
    current_user: CurrentUser = Depends(get_current_user_for_audit),
    list_invitations_use_case=Depends(list_invitations_use_case),
    settings=Depends(get_settings_dependency),
) -> List[InvitationResponseDTO]:
    """
    List all pending invitations for the organization.

    Returns a list of all pending invitations with their details including:
    - Invitation ID (for re-inviting)
    - Email address
    - Role and permissions
    - Status and expiration
    - Invitation link
    """
    # Determine organization_id based on user type
    if current_user.user_type == "admin":
        # Admin users must provide organization_id
        if organization_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="organization_id is required for admin users",
            )
        target_org_id = organization_id
    else:
        # Org users use their own organization from context
        target_org_id = current_user.organization_id

    invitations = await list_invitations_use_case.execute(
        organization_id=target_org_id,
        base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
    )
    return invitations


@router.post(
    "/invite",
    response_model=InvitationResponseDTO,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RequireAdmin)],
    summary="Create Invitation",
    description="""Invite a new user to the organization.

**Authentication Required**
**Required Role:** Admin

**Request Body:**
- `email`: Email address to invite
- `role`: Role (`admin` or `user`)
- `permissions`: List of specific permissions
- `message`: Personal message (optional)
- `expires_in_hours`: Expiration time (default 48h)

**Example:**
```json
{
  "email": "colleague@example.com",
  "role": "user",
  "message": "Join our team!"
}
```
    """,
    operation_id="create_invitation",
)
async def create_invitation(
    payload: CreateInvitationDTO,
    organization_id: Optional[int] = Query(
        None, description="Organization ID (required for admin users)"
    ),
    current_user: CurrentUser = Depends(get_current_user_for_audit),
    create_invitation_use_case=Depends(create_invitation_use_case),
    settings=Depends(get_settings_dependency),
) -> InvitationResponseDTO:
    """
    Create and send an organization invitation.

    - **email**: Email address to invite
    - **role**: Role to assign (e.g., 'USER', 'ADMIN')
    - **permissions**: List of permissions to grant
    - **message**: Optional personal message for the invitee
    - **expires_in_hours**: Invitation expiration in hours (default 48, max 168)
    - **organization_id**: Organization ID (required for admin users, optional for org users)
    """
    try:
        # Determine organization_id: use query param if provided, otherwise use current user's org
        target_org_id = (
            organization_id
            if organization_id is not None
            else current_user.organization_id
        )

        # Validate that we have an organization_id
        if target_org_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="organization_id is required. Please provide it as a query parameter.",
            )

        invitation = await create_invitation_use_case.execute(
            dto=payload,
            organization_id=target_org_id,
            invited_by_id=current_user.id,
            base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
        )
        return invitation
    except (OrgUserAlreadyExistsError, OrganizationNotFoundError) as e:
        # Use structured exception
        raise e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/invite/verify",
    response_model=VerifyInvitationResponseDTO,
    summary="Verify Invitation Token",
    description="""Verify if an invitation token is valid.

**Public Endpoint**

**Request Body:**
- `token`: Invitation token from email

**Returns:**
- Invitation details (email, org name, etc.)
- Verification status

**Example:**
```json
{
  "token": "valid_token_xyz"
}
```
    """,
    operation_id="verify_invitation",
)
async def verify_invitation(
    payload: VerifyInvitationDTO,
    verify_invitation_use_case=Depends(verify_invitation_use_case),
    settings=Depends(get_settings_dependency),
) -> VerifyInvitationResponseDTO:
    """
    Verify an invitation token.

    - **token**: Invitation token received in email

    Returns invitation details if valid, with complete invite link.
    """
    try:
        result = await verify_invitation_use_case.execute(
            dto=payload,
            base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
        )
        return result
    except (InvitationNotFoundError, InvitationCannotBeReinvitedError) as e:
        # Re-raise domain exceptions directly
        raise e


@router.post(
    "/invite/accept",
    response_model=AcceptInvitationResponseDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Accept Invitation",
    description="""Accept an invitation and complete registration.

**Public Endpoint**

**Request Body:**
- `token`: Invitation token
- `name`: Full Name
- `username`: Desired Username
- `password`: Password
- `confirm_password`: Confirm Password

**Example:**
```json
{
  "token": "valid_token_xyz",
  "username": "newuser",
  "password": "SecurePass123!",
  "confirm_password": "SecurePass123!"
}
```
    """,
    operation_id="accept_invitation",
)
async def accept_invitation(
    payload: AcceptInvitationDTO,
    accept_invitation_use_case=Depends(accept_invitation_use_case),
) -> AcceptInvitationResponseDTO:
    """
    Accept an invitation and create user account.

    - **token**: Invitation token received in email
    - **name**: User's full name
    - **username**: Desired username (unique per organization)
    - **password**: New password (min 8 chars, uppercase + number required)
    - **confirm_password**: Confirm new password
    """
    try:
        result = await accept_invitation_use_case.execute(dto=payload)
        return result
    except (
        InvitationNotFoundError,
        InvitationCannotBeReinvitedError,
        OrgUserAlreadyExistsError,
    ) as e:
        raise e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/invite/{invitation_id}/reinvite",
    response_model=InvitationResponseDTO,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(RequireAdmin)],
    summary="Resend Invitation",
    description="""Resend an existing invitation to a user.

**Authentication Required**
**Required Role:** Admin

**Path Parameters:**
- `invitation_id`: ID of the invitation

**Request Body:**
- `expires_in_hours`: (Optional) New expiration time

**Example:**
```
POST /api/v1/org-users/invite/123/reinvite
```
    """,
    operation_id="reinvite_user",
)
async def reinvite_user(
    invitation_id: int,
    organization_id: Optional[int] = Query(
        None, description="Organization ID (required for admin users)"
    ),
    current_user: CurrentUser = Depends(get_current_user_for_audit),
    reinvite_user_use_case=Depends(reinvite_user_use_case),
    settings=Depends(get_settings_dependency),
) -> InvitationResponseDTO:
    """
    Re-send an organization invitation.

    - **invitation_id**: ID of the invitation to re-invite
    - **organization_id**: Organization ID (required for admin users, optional for org users)
    - **expires_in_hours**: Optional new expiration time in hours (default 48, max 168)
    """
    try:
        # Determine organization_id based on user type
        if current_user.user_type == "admin":
            # Admin users must provide organization_id
            if organization_id is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="organization_id is required for admin users",
                )
            target_org_id = organization_id
        else:
            # Org users use their own organization from context
            target_org_id = current_user.organization_id

        invitation = await reinvite_user_use_case.execute(
            invitation_id=invitation_id,
            organization_id=target_org_id,
            invited_by_id=current_user.id,
            base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
        )
        return invitation
    except (InvitationNotFoundError, InvitationCannotBeReinvitedError) as e:
        raise e


# ==================== USER MANAGEMENT ENDPOINTS ====================


@router.get(
    "/{user_id}",
    response_model=OrgUserResponseDTO,
    dependencies=[Depends(RequireAdmin)],
    summary="Get Organization User",
    description="""Get details of a specific organization user.

**Authentication Required**
**Required Role:** Admin

**Path Parameters:**
- `user_id`: ID of the organization user

**Returns:**
- User profile details

**Example:**
```
GET /api/v1/org-users/123
```
    """,
    operation_id="get_org_user_by_id",
)
async def get_org_user_by_id(
    user_id: int,
    get_use_case=Depends(get_org_user_by_id_use_case),
    current_user: CurrentUser = Depends(get_current_user_for_audit),
) -> OrgUserResponseDTO:
    """Get organization user by ID."""
    try:
        user = await get_use_case.execute(user_id)
        return OrgUserResponseDTO.model_validate(
            map_entity_to_response(user), from_attributes=True
        )
    except OrgUserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )


@router.put(
    "/{user_id}",
    response_model=OrgUserResponseDTO,
    dependencies=[Depends(RequireAdmin)],
    summary="Update Organization User",
    description="""Update an organization user's details.

**Authentication Required**
**Required Role:** Admin

**Path Parameters:**
- `user_id`: ID of the organization user

**Request Body:**
- `name`: New full name (optional)
- `email`: New email (optional)
- `username`: New username (optional)


**Notes:**
- Cannot change password here
- Cannot change active status here

**Example:**
```json
{
  "name": "Updated Name",

}
```
    """,
    operation_id="update_org_user",
)
async def update_org_user(
    user_id: int,
    request: UpdateOrgUserRequest,
    update_use_case=Depends(update_org_user_use_case),
    current_user: CurrentUser = Depends(get_current_user_for_audit),
) -> OrgUserResponseDTO:
    """Update organization user."""
    try:
        user = await update_use_case.execute(
            user_id, request, actor_id=current_user.sub
        )
        return OrgUserResponseDTO.model_validate(
            map_entity_to_response(user), from_attributes=True
        )
    except OrgUserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )
    except OrgUserAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(RequireAdmin)],
    summary="Delete Organization User",
    description="""Soft delete an organization user.

**Authentication Required**
**Required Role:** Admin

**Path Parameters:**
- `user_id`: ID of the organization user

**Behavior:**
- Performs soft delete (marks as deleted)
- User becomes inactive
- Cannot delete own account
- Regular users cannot delete admins

**Example:**
```
DELETE /api/v1/org-users/123
```
    """,
    operation_id="delete_org_user",
)
async def delete_org_user(
    user_id: int,
    delete_use_case=Depends(delete_org_user_use_case),
    get_user_use_case=Depends(get_org_user_by_id_use_case),
    current_user: CurrentUser = Depends(get_current_user_for_audit),
) -> None:
    """Delete organization user."""
    # Prevent self-deletion
    if user_id == current_user.sub:
        logger.warning(
            f"Org user {current_user.sub} attempted to delete their own account - access denied"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete your own account",
        )

    # Security check: Regular org users cannot delete org user admins
    if current_user.role != OrgUserRoleEnum.ADMIN:
        # Get the target user to check if they're an org admin
        target_user = await get_user_use_case.execute(user_id)

        if target_user and target_user.role == OrgUserRoleEnum.ADMIN:
            logger.warning(
                f"Org user {current_user.sub} attempted to delete org admin {user_id} - access denied"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Regular org users cannot delete org admin accounts",
            )

    try:
        is_admin = getattr(current_user, "user_type", "") == "admin"
        await delete_use_case.execute(
            user_id, actor_id=current_user.sub, actor_is_admin=is_admin
        )
    except OrgUserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )


@router.post(
    "/{user_id}/restore",
    response_model=OrgUserResponseDTO,
    dependencies=[Depends(RequireAdmin)],
    summary="Restore Organization User",
    description="""Restore a soft-deleted organization user.

**Authentication Required**
**Required Role:** Admin

**Path Parameters:**
- `user_id`: ID of the organization user

**Behavior:**
- Restores user to active status
- Cannot restore own account (since you must be active to be admin)
- Regular users cannot restore admins

**Example:**
```
POST /api/v1/org-users/123/restore
```
    """,
    operation_id="restore_org_user",
)
async def restore_org_user(
    user_id: int,
    restore_use_case=Depends(restore_org_user_use_case),
    get_user_use_case=Depends(get_org_user_by_id_use_case),
    current_user: CurrentUser = Depends(get_current_user_for_audit),
) -> OrgUserResponseDTO:
    """Restore a soft-deleted organization user."""
    try:
        # Prevent self-restore
        if user_id == current_user.sub:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot restore your own account",
            )

        is_admin = getattr(current_user, "user_type", "") == "admin"
        actor_role = getattr(current_user, "role", None)

        user = await restore_use_case.execute(
            user_id,
            actor_id=current_user.sub,
            actor_role=actor_role,
            actor_is_admin=is_admin,
        )
        return OrgUserResponseDTO.model_validate(
            map_entity_to_response(user), from_attributes=True
        )
    except OrgUserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/{user_id}/activate",
    response_model=OrgUserResponseDTO,
    dependencies=[Depends(RequireAdmin)],
    summary="Activate Organization User",
    description="""Activate an inactive organization user.

**Authentication Required**
**Required Role:** Admin

**Path Parameters:**
- `user_id`: ID of the organization user

**Request Body:**
- `reason`: (Optional) Reason for activation

**Behavior:**
- Sets user status to active
- Cannot activate own account (must be active to be admin)

**Example:**
```json
{
  "reason": "Payment received"
}
```
    """,
    operation_id="activate_org_user",
)
async def activate_org_user(
    user_id: int,
    request: ActivateOrgUserDTO,
    activate_use_case=Depends(activate_org_user_use_case),
    get_user_use_case=Depends(get_org_user_by_id_use_case),
    current_user: CurrentUser = Depends(get_current_user_for_audit),
) -> OrgUserResponseDTO:
    """Activate organization user."""
    try:
        # Prevent self-activation
        if user_id == current_user.sub:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot activate your own account",
            )

        # Security check: Regular org users cannot activate org user admins
        if current_user.role != OrgUserRoleEnum.ADMIN:
            # Get the target user to check if they're an org admin
            target_user = await get_user_use_case.execute(user_id)

            if target_user and target_user.role == OrgUserRoleEnum.ADMIN:
                logger.warning(
                    f"Org user {current_user.sub} attempted to activate org admin {user_id} - access denied"
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Regular org users cannot activate org admin accounts",
                )

        # The activated_by information is passed to the use case through current_user parameter
        user = await activate_use_case.execute(
            user_id, request, actor_id=current_user.sub
        )
        return OrgUserResponseDTO.model_validate(
            map_entity_to_response(user), from_attributes=True
        )
    except OrgUserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/{user_id}/deactivate",
    response_model=OrgUserResponseDTO,
    dependencies=[Depends(RequireAdmin)],
    summary="Deactivate Organization User",
    description="""Deactivate an active organization user.

**Authentication Required**
**Required Role:** Admin

**Path Parameters:**
- `user_id`: ID of the organization user

**Request Body:**
- `reason`: (Optional) Reason for deactivation

**Behavior:**
- Sets user status to inactive
- Cannot deactivate own account

**Example:**
```json
{
  "reason": "Policy violation"
}
```
    """,
    operation_id="deactivate_org_user",
)
async def deactivate_org_user(
    user_id: int,
    request: DeactivateOrgUserDTO,
    deactivate_use_case=Depends(deactivate_org_user_use_case),
    get_user_use_case=Depends(get_org_user_by_id_use_case),
    current_user: CurrentUser = Depends(get_current_user_for_audit),
) -> OrgUserResponseDTO:
    """Deactivate organization user."""
    try:
        # Prevent self-deactivation
        if user_id == current_user.sub:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot deactivate your own account",
            )

        # Security check: Regular org users cannot deactivate org user admins
        if current_user.role != OrgUserRoleEnum.ADMIN:
            # Get the target user to check if they're an org admin
            target_user = await get_user_use_case.execute(user_id)

            if target_user and target_user.role == OrgUserRoleEnum.ADMIN:
                logger.warning(
                    f"Org user {current_user.sub} attempted to deactivate org admin {user_id} - access denied"
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Regular org users cannot deactivate org admin accounts",
                )

        # The deactivated_by information is passed to the use case through current_user parameter
        user = await deactivate_use_case.execute(
            user_id, request, actor_id=current_user.sub
        )
        return OrgUserResponseDTO.model_validate(
            map_entity_to_response(user), from_attributes=True
        )
    except OrgUserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
