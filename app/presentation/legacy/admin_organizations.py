"""
Legacy Admin Organizations API Compatibility Layer

Provides backward compatibility for old organization management endpoints.
Maps old endpoints to new organizations and org-users APIs.

 DEPRECATED: These endpoints are deprecated and will be removed in a future version.
Please migrate to /api/v1/organizations/* and /api/v1/org-users/* endpoints.
"""

from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, status, Query
from loguru import logger
from pydantic import BaseModel, ConfigDict, ValidationError

from app.application.organizations.dto.request.activate import (
    ActivateOrganizationDTO,
    DeactivateOrganizationDTO,
)
from app.application.organizations.dto.request.create import CreateOrganizationRequest
from app.application.organizations.dto.request.delete import DeleteOrganizationDTO
from app.application.organizations.dto.request.update import UpdateOrganizationRequest
from app.core.auth import require_admin, require_superadmin
from app.core.auth.models import CurrentUser
from app.domain.enums import (
    OrgUserRoleEnum,
    OrgUserStatusEnum,
    OrgUserPermissionEnum,
    OrganizationStatusEnum,
)
from app.presentation.v1.org_users.dependencies import (
    create_invitation_use_case,
    verify_invitation_use_case,
    accept_invitation_use_case,
    get_settings_dependency,
    activate_org_user_use_case,
    deactivate_org_user_use_case,
)
from app.presentation.v1.organizations.dependencies import (
    create_organization_use_case,
    list_organizations_use_case,
    get_organization_by_id_use_case,
    update_organization_use_case,
    delete_organization_use_case,
    activate_organization_use_case,
    deactivate_organization_use_case,
)

router = APIRouter(
    prefix="/organizations",
    tags=[" Legacy Organizations (Deprecated)"],
)


from .utils import safe_isoformat, LegacySuccessResponse


def map_status_to_legacy(status: str | OrgUserStatusEnum) -> str:
    """Map OrgUserStatusEnum to legacy string."""
    if hasattr(status, "value"):
        return status.value
    return str(status)


def map_organization_status_to_legacy(
    status: OrganizationStatusEnum, is_active: bool
) -> str:
    """Map OrganizationStatusEnum to legacy string.

    Modifies default behavior to show 'pending' organizations as 'invited'.
    """
    if status == OrganizationStatusEnum.PENDING:
        return "invited"
    return "active" if is_active else "inactive"


def map_role_to_legacy(role: str | OrgUserRoleEnum) -> str:
    """Map OrgUserRoleEnum to legacy string."""
    if hasattr(role, "value"):
        return role.value
    return str(role)


def map_permissions_to_legacy(
    permissions: List[str | OrgUserPermissionEnum] | None,
) -> Optional[List[str]]:
    """Map list of OrgUserPermissionEnum to legacy strings.

    Legacy only supports: "analytics", "LLM", "reports", "users"
    """
    if not permissions:
        return None

    legacy_perms = []
    # Reverse mapping from new to old
    NEW_TO_OLD_PERMISSIONS = {
        "analytics:view": "analytics",
        "llm:use": "LLM",
        "reports:view": "reports",
        "users:view": "users",
    }

    for perm in permissions:
        perm_val = perm.value if hasattr(perm, "value") else str(perm)
        # Only map known legacy permissions, ignore others
        if perm_val in NEW_TO_OLD_PERMISSIONS:
            legacy_perms.append(NEW_TO_OLD_PERMISSIONS[perm_val])

    return legacy_perms if legacy_perms else None


# Legacy request/response models
class LegacyOrganizationCreateRequest(BaseModel):
    """Legacy organization create request - matches old framework"""

    name: str


class LegacyOrganizationUpdateRequest(BaseModel):
    """Legacy organization update request - matches old framework"""

    name: str


class LegacyOrgUserInviteRequest(BaseModel):
    """Legacy org user invite request - matches old framework

    Only accepts the old framework's 4 permissions:
    - "analytics": Access to analytics features
    - "LLM": Access to LLM features
    - "reports": Access to reports features
    - "users": Access to user management features
    """

    email: str
    role: str
    permissions: Optional[List[str]] = None  # Required if role is 'user'
    first_name: Optional[str] = None
    last_name: Optional[str] = None

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "email": "user@example.com",
                    "role": "user",
                    "permissions": ["analytics", "LLM"],
                    "first_name": "John",
                    "last_name": "Doe",
                },
                {"email": "admin@example.com", "role": "admin", "permissions": None},
            ]
        }
    )


class LegacyOrgUserChangeRoleRequest(BaseModel):
    """Legacy org user change role request"""

    role: str
    permissions: Optional[List[str]] = None


class LegacyVerifyInviteRequest(BaseModel):
    """Legacy verify invite request"""

    token: str


class LegacySetPasswordRequest(BaseModel):
    """Legacy set password request"""

    token: str
    password: str


@router.post("/", response_model=LegacySuccessResponse, deprecated=True)
async def legacy_create_organization(
    payload: LegacyOrganizationCreateRequest,
    use_case=Depends(create_organization_use_case),
    current_user: CurrentUser = Depends(require_admin),
):
    """
    Legacy create organization endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/organizations
    """
    logger.warning(
        "Legacy API called: POST /api/v1/admin/organizations - "
        "Please migrate to POST /api/v1/organizations"
    )

    try:
        # Convert legacy request to new format
        # Use name as external_ref for backward compatibility
        new_payload = CreateOrganizationRequest(
            name=payload.name,
            external_ref=payload.name,  # Copy of name for external_ref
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
    result = await use_case.execute(request=new_payload, actor_id=current_user.id)

    # Convert to legacy response format
    # Old framework response: id, name, status, created_at, updated_at, user_count
    legacy_response = {
        "success": True,
        "message": "Organization created successfully",
        "data": {
            "id": result.id,
            "name": result.name,
            "status": map_organization_status_to_legacy(
                result.status, result.is_active
            ),
            "created_at": safe_isoformat(
                result.created_at if hasattr(result, "created_at") else None
            ),
            "updated_at": safe_isoformat(
                result.updated_at if hasattr(result, "updated_at") else None
            ),
            "user_count": None,  # Not available in create response
        },
    }

    return legacy_response


class LegacyOrganizationListRequest(BaseModel):
    """Legacy organization list request parameters"""

    page: int = 1
    limit: int = 20
    name: Optional[str] = None
    status: Optional[str] = None
    sort_by: str = "created_at"
    sort_order: str = "desc"


class LegacyOrgUserListRequest(BaseModel):
    """Legacy org user list request parameters"""

    page: int = Query(1, description="Page number", ge=1)
    limit: int = Query(10, description="Page size", ge=1, le=100)
    organization_id: Optional[int] = Query(None, description="Organization ID")
    email: Optional[str] = Query(None, description="Email to search for")
    status: Optional[str] = Query(None, description="User status to filter by")
    sort_by: str = Query("created_at", description="Sort by field")
    sort_order: str = Query("desc", description="Sort order")
    include_invitations: bool = Query(
        True, description="Include pending invitations in response"
    )


@router.get("/", response_model=LegacySuccessResponse, deprecated=True)
async def legacy_list_organizations(
    request: LegacyOrganizationListRequest = Depends(),
    use_case=Depends(list_organizations_use_case),
    current_user: CurrentUser = Depends(require_admin),
):
    """
    Legacy list organizations endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    GET /api/v1/organizations
    """
    logger.warning(
        "Legacy API called: GET /api/v1/admin/organizations - "
        "Please migrate to GET /api/v1/organizations"
    )

    # Handle limit alias? Old API used 'limit', new DTO uses 'limit' but code used 'page_size'
    effective_limit = request.limit
    skip = (request.page - 1) * effective_limit

    orgs, total_count = await use_case.execute(
        skip=skip,
        limit=effective_limit,
        include_deleted=False,
        status=request.status,
        sort_by=request.sort_by,
        sort_order=request.sort_order,
        search=request.name,
    )

    legacy_response = {
        "success": True,
        "message": "Organizations retrieved successfully",
        "data": {
            "data": [
                {
                    "id": org.id,
                    "name": org.name,
                    "status": map_organization_status_to_legacy(
                        org.status, org.is_active
                    ),
                    "created_at": safe_isoformat(org.created_at),
                    "updated_at": safe_isoformat(org.updated_at),
                    "user_count": org.user_count,
                }
                for org in orgs
            ],
            "pagination": {
                "page": request.page,
                "page_size": effective_limit,
                "total": total_count,  # Use total count of all organizations, not just current page
            },
        },
    }

    return legacy_response


# Additional legacy endpoints for org users
@router.get("/users", response_model=LegacySuccessResponse, deprecated=True)
async def legacy_list_org_users(
    request: LegacyOrgUserListRequest = Depends(),
    current_user: CurrentUser = Depends(require_admin),
    settings=Depends(get_settings_dependency),
):
    """
    Legacy list organization users endpoint.

    DEPRECATED: This endpoint is deprecated. Please use:
    GET /api/v1/org-users

    Returns both accepted org users AND pending invitations.
    """
    logger.warning(
        "Legacy API called: GET /api/v1/admin/organizations/users - "
        "Please migrate to GET /api/v1/org-users"
    )

    from app.presentation.v1.org_users.dependencies import (
        list_org_users_use_case,
        list_invitations_use_case,
    )
    from app.application.org_users.dto.request.list import (
        ListOrgUserDTO,
        SortField,
        SortOrder as DtoSortOrder,
    )
    from app.domain.enums import OrgUserStatusEnum, InvitationStatusEnum

    # Map status string to Enum
    status_enum = None
    if request.status:
        try:
            status_enum = OrgUserStatusEnum(request.status.upper())
        except ValueError:
            pass

    # Get accepted org users
    list_request = ListOrgUserDTO(
        page=request.page,
        limit=request.limit,
        organization_id=request.organization_id,
        search=request.email,
        status=status_enum,
        sort_by=SortField(request.sort_by)
        if request.sort_by in [e.value for e in SortField]
        else SortField.CREATED_AT,
        sort_order=DtoSortOrder(request.sort_order)
        if request.sort_order in [e.value for e in DtoSortOrder]
        else DtoSortOrder.DESC,
        include_inactive=True,
    )

    use_case = await list_org_users_use_case()
    result = await use_case.execute(list_request)

    # Combine org users into response list
    combined_users = []

    # Add accepted org users
    for user in result.items:
        combined_users.append(
            {
                "id": user.id,
                "name": user.name if hasattr(user, "name") else user.email,
                "email": user.email,
                "organization_id": user.organization_id,
                "status": map_status_to_legacy(user.status),
                "role": map_role_to_legacy(user.role),
                "permissions": map_permissions_to_legacy(user.permissions)
                if hasattr(user, "permissions")
                else None,
                "created_at": safe_isoformat(user.created_at),
                "updated_at": safe_isoformat(user.updated_at),
            }
        )

    # Determine if we should include invitations based on status filter
    should_include_invitations = request.include_invitations
    if request.status:
        # If status is filtered, only include invitations if status is 'invited' or 'pending'
        # or if we are filtering for something that matches invitation status
        status_lower = request.status.lower()
        if status_lower not in ["invited", "pending"]:
            should_include_invitations = False

    # Optionally get pending invitations for the same organization
    if should_include_invitations and request.organization_id:
        try:
            invitations_use_case = await list_invitations_use_case()
            invitations = await invitations_use_case.execute(
                organization_id=request.organization_id,
                base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
            )

            # Add invitations to the list
            for invitation in invitations:
                # Map invitation status to user status
                if invitation.status == InvitationStatusEnum.PENDING.value:
                    legacy_status = "invited"
                elif invitation.status == InvitationStatusEnum.ACCEPTED.value:
                    continue  # Skip, should already be in org_users
                elif invitation.status == InvitationStatusEnum.EXPIRED.value:
                    legacy_status = "invitation_expired"
                else:
                    legacy_status = invitation.status

                combined_users.append(
                    {
                        "id": invitation.id,  # Use numeric ID only
                        "name": invitation.email.split("@")[
                            0
                        ],  # Generate name from email
                        "email": invitation.email,
                        "organization_id": invitation.organization_id,
                        "status": legacy_status,
                        "role": map_role_to_legacy(invitation.role),
                        "permissions": map_permissions_to_legacy(invitation.permissions)
                        if hasattr(invitation, "permissions") and invitation.permissions
                        else None,
                        "created_at": invitation.created_at,
                        "updated_at": invitation.created_at,  # Invitations don't have updated_at
                    }
                )
        except Exception as e:
            logger.error(f"Failed to fetch invitations: {e}")
            # Continue without invitations if there's an error

    # Sort combined list by created_at
    if request.sort_by == "created_at":
        reverse = request.sort_order.lower() == "desc"
        combined_users.sort(key=lambda x: x.get("created_at") or "", reverse=reverse)

    message = "Organization users retrieved successfully"
    if request.include_invitations:
        message = "Organization users and invitations retrieved successfully"

    legacy_response = {
        "success": True,
        "message": message,
        "data": {
            "data": combined_users,
            "pagination": {
                "page": request.page,
                "page_size": request.limit,
                "total": len(combined_users),
            },
        },
    }

    return legacy_response


@router.get("/{organization_id}", response_model=LegacySuccessResponse, deprecated=True)
async def legacy_get_organization(
    organization_id: int,
    use_case=Depends(get_organization_by_id_use_case),
    current_user: CurrentUser = Depends(require_admin),
):
    """
    Legacy get organization endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    GET /api/v1/organizations/{organization_id}
    """
    logger.warning(
        f"Legacy API called: GET /api/v1/admin/organizations/{organization_id} - "
        f"Please migrate to GET /api/v1/organizations/{organization_id}"
    )

    org = await use_case.execute(organization_id)

    legacy_response = {
        "success": True,
        "message": "Organization retrieved successfully",
        "data": {
            "id": org.id,
            "name": org.name,
            "status": map_organization_status_to_legacy(org.status, org.is_active),
            "created_at": safe_isoformat(org.created_at),
            "updated_at": safe_isoformat(org.updated_at),
            "user_count": None,
        },
    }

    return legacy_response


@router.put("/{organization_id}", response_model=LegacySuccessResponse, deprecated=True)
async def legacy_update_organization(
    organization_id: int,
    payload: LegacyOrganizationUpdateRequest,
    use_case=Depends(update_organization_use_case),
    current_user: CurrentUser = Depends(require_admin),
):
    """
    Legacy update organization endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    PUT /api/v1/organizations/{organization_id}

    Migration notes:
    - Status changes should use dedicated activate/deactivate endpoints
    """
    logger.warning(
        f"Legacy API called: PUT /api/v1/admin/organizations/{organization_id} - "
        f"Please migrate to PUT /api/v1/organizations/{organization_id}"
    )

    try:
        # Convert legacy request to new format
        # Use name as external_ref for backward compatibility
        new_payload = UpdateOrganizationRequest(
            name=payload.name,
            external_ref=payload.name,  # Copy of name for external_ref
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
    result = await use_case.execute(
        organization_id=organization_id,
        request=new_payload,
        actor_id=current_user.id,
    )

    # Convert to legacy response format
    # Old framework response: id, name, status, created_at, updated_at, user_count
    legacy_response = {
        "success": True,
        "message": "Organization updated successfully",
        "data": {
            "id": result.id,
            "name": result.name,
            "status": map_organization_status_to_legacy(
                result.status, result.is_active
            ),
            "created_at": safe_isoformat(
                result.created_at if hasattr(result, "created_at") else None
            ),
            "updated_at": safe_isoformat(
                result.updated_at if hasattr(result, "updated_at") else None
            ),
            "user_count": None,  # Would need to query org users to get this
        },
    }

    return legacy_response


@router.delete(
    "/{organization_id}", response_model=LegacySuccessResponse, deprecated=True
)
async def legacy_delete_organization(
    organization_id: int,
    use_case=Depends(delete_organization_use_case),
    current_user: CurrentUser = Depends(require_superadmin),
):
    """
    Legacy delete organization endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    DELETE /api/v1/organizations/{organization_id}

    Migration notes:
    - New API requires reason in request body
    - Performs soft delete by default
    """
    logger.warning(
        f"Legacy API called: DELETE /api/v1/admin/organizations/{organization_id} - "
        f"Please migrate to DELETE /api/v1/organizations/{organization_id}"
    )

    # Create delete request with default reason
    delete_request = DeleteOrganizationDTO(
        reason="Deleted via legacy API (no reason provided)"
    )

    # Call new API
    await use_case.execute(
        request=delete_request,
        organization_id=organization_id,
        actor_id=current_user.id,
    )

    # Convert to legacy response format
    legacy_response = {
        "success": True,
        "message": "Organization deleted successfully",
        "data": None,
    }

    return legacy_response


@router.put(
    "/{organization_id}/activate", response_model=LegacySuccessResponse, deprecated=True
)
async def legacy_activate_organization(
    organization_id: int,
    use_case=Depends(activate_organization_use_case),
    current_user: CurrentUser = Depends(require_admin),
):
    """
    Legacy activate organization endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/organizations/{organization_id}/activate

    Migration notes:
    - Changed from PUT to POST
    - New API requires reason in request body
    """
    logger.warning(
        f"Legacy API called: PUT /api/v1/admin/organizations/{organization_id}/activate - "
        f"Please migrate to POST /api/v1/organizations/{organization_id}/activate"
    )

    # Create activation request with default reason
    activate_request = ActivateOrganizationDTO(reason="Activated via legacy API")

    try:
        # Call new API
        result = await use_case.execute(
            request=activate_request,
            organization_id=organization_id,
            actor_id=current_user.id,
        )

        # Convert to legacy response format
        # Old framework response: id, name, status, created_at, updated_at, user_count
        legacy_response = {
            "success": True,
            "message": "Organization activated successfully",
            "data": {
                "id": result.id,
                "name": result.name,
                "status": map_organization_status_to_legacy(
                    result.status, result.is_active
                ),
                "created_at": safe_isoformat(
                    result.created_at if hasattr(result, "created_at") else None
                ),
                "updated_at": safe_isoformat(
                    result.updated_at if hasattr(result, "updated_at") else None
                ),
                "user_count": None,  # Would need to query org users to get this
            },
        }

        return legacy_response
    except Exception as e:
        # Import domain exceptions
        from app.domain.organizations.exceptions import (
            OrganizationNotFoundError,
            OrganizationAlreadyActiveError,
        )

        # Handle specific exceptions with appropriate status codes
        if isinstance(e, (OrganizationNotFoundError, OrganizationAlreadyActiveError)):
            raise e
        elif isinstance(e, ValueError):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
        else:
            if isinstance(e, HTTPException):
                raise e
            # Log unexpected errors
            logger.error(
                f"Unexpected error in legacy_activate_organization: {str(e)}",
                exc_info=e,
                extra={
                    "organization_id": organization_id,
                    "actor_id": current_user.id,
                    "error_type": type(e).__name__,
                },
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to activate organization: {str(e)}",
            )


@router.put(
    "/{organization_id}/deactivate",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_deactivate_organization(
    organization_id: int,
    use_case=Depends(deactivate_organization_use_case),
    current_user: CurrentUser = Depends(require_superadmin),
):
    """
    Legacy deactivate organization endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/organizations/{organization_id}/deactivate

    Migration notes:
    - Changed from PUT to POST
    - New API requires reason in request body
    """
    logger.warning(
        f"Legacy API called: PUT /api/v1/admin/organizations/{organization_id}/deactivate - "
        f"Please migrate to POST /api/v1/organizations/{organization_id}/deactivate"
    )

    # Create deactivation request with default reason
    deactivate_request = DeactivateOrganizationDTO(reason="Deactivated via legacy API")

    try:
        # Call new API
        result = await use_case.execute(
            request=deactivate_request,
            organization_id=organization_id,
            actor_id=current_user.id,
        )

        # Convert to legacy response format
        # Old framework response: id, name, status, created_at, updated_at, user_count
        legacy_response = {
            "success": True,
            "message": "Organization deactivated successfully",
            "data": {
                "id": result.id,
                "name": result.name,
                "status": map_organization_status_to_legacy(
                    result.status, result.is_active
                ),
                "created_at": safe_isoformat(
                    result.created_at if hasattr(result, "created_at") else None
                ),
                "updated_at": safe_isoformat(
                    result.updated_at if hasattr(result, "updated_at") else None
                ),
                "user_count": None,  # Would need to query org users to get this
            },
        }

        return legacy_response
    except Exception as e:
        # Import domain exceptions
        from app.domain.organizations.exceptions import (
            OrganizationNotFoundError,
            OrganizationAlreadyInactiveError,
        )

        # Handle specific exceptions with appropriate status codes
        if isinstance(e, (OrganizationNotFoundError, OrganizationAlreadyInactiveError)):
            raise e
        elif isinstance(e, ValueError):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
        else:
            if isinstance(e, HTTPException):
                raise e
            # Log unexpected errors
            logger.error(
                f"Unexpected error in legacy_deactivate_organization: {str(e)}",
                exc_info=e,
                extra={
                    "organization_id": organization_id,
                    "actor_id": current_user.id,
                    "error_type": type(e).__name__,
                },
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to deactivate organization: {str(e)}",
            )


@router.post(
    "/{organization_id}/invite-user",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_invite_org_user(
    organization_id: int,
    invite_data: LegacyOrgUserInviteRequest,
    current_user: CurrentUser = Depends(require_admin),
    use_case=Depends(create_invitation_use_case),
    settings=Depends(get_settings_dependency),
):
    """
    Legacy invite organization user endpoint.

    DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/org-users/invite

    **Permission Validation:**
    This endpoint only accepts the old framework's 4 permissions:
    - `"analytics"` - Access to analytics features (maps to analytics:view)
    - `"LLM"` - Access to LLM features (maps to llm:use)
    - `"reports"` - Access to reports features (maps to reports:view)
    - `"users"` - Access to user management (maps to users:view)

    Any other permission value will be rejected with a 400 error.

    **Role-based Rules:**
    - If role is "user": permissions array is REQUIRED and must contain at least one permission
    - If role is "admin": permissions must be empty or null

    **Examples:**
    ```json
    // Invite user with permissions
    {
        "email": "user@example.com",
        "role": "user",
        "permissions": ["analytics", "LLM", "reports"]
    }

    // Invite admin (no permissions)
    {
        "email": "admin@example.com",
        "role": "admin"
    }
    ```

    Migration notes:
    - Endpoint moved to org-users module
    - organization_id now in request body instead of path
    - New API uses granular permissions (resource:action format)
    """
    logger.warning(
        f"Legacy API called: POST /api/v1/admin/organizations/{organization_id}/invite-user - "
        f"Please migrate to POST /api/v1/org-users/invite"
    )

    # Import here to avoid circular dependency
    from app.domain.org_users.exceptions import (
        OrgUserAlreadyExistsError,
        OrgUserDomainError,
    )
    from app.domain.organizations.exceptions import OrganizationNotFoundError
    from app.application.org_users.dto.request.invite import CreateInvitationDTO

    try:
        # Convert legacy request to new format
        # Note: first_name and last_name are not supported in new API
        # They will be set when the user accepts the invitation

        # Old framework only had 4 permissions: analytics, LLM, reports, users
        # Map them to new framework's granular permissions
        OLD_FRAMEWORK_PERMISSIONS = {
            "analytics": "analytics:view",  # Map to ANALYTICS_VIEW
            "LLM": "llm:use",  # Map to LLM_USE
            "reports": "reports:view",  # Map to REPORTS_VIEW
            "users": "users:view",  # Map to USERS_VIEW
        }

        # Validate and convert permissions
        from app.domain.enums.organization import OrgUserPermissionEnum

        permissions_enum = []
        if invite_data.permissions:
            for perm in invite_data.permissions:
                # Validate against old framework permissions
                perm_str = str(perm)
                if perm_str not in OLD_FRAMEWORK_PERMISSIONS:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid permission: {perm_str}. Allowed: {list(OLD_FRAMEWORK_PERMISSIONS.keys())}",
                    )
                permissions_enum.append(
                    OrgUserPermissionEnum(OLD_FRAMEWORK_PERMISSIONS[perm_str])
                )

        # Create new invitation request
        new_payload = CreateInvitationDTO(
            email=invite_data.email,
            role=invite_data.role,  # Will be validated by use case
            permissions=permissions_enum,
            # Note: first_name/last_name ignored as per new API design
            message=None,  # Legacy API doesn't support personal message
            expires_in_hours=48,  # Default expiration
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
        # Call new API with correct parameters
        result = await use_case.execute(
            dto=new_payload,
            organization_id=organization_id,
            invited_by_id=current_user.id,
            base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
        )
    except OrgUserAlreadyExistsError as e:
        # User already exists in organization
        raise e
    except OrgUserDomainError as e:
        # Other domain errors (like pending invitation)
        raise e
    except OrganizationNotFoundError as e:
        # Organization not found
        raise e
    except ValidationError as e:
        # Pydantic validation errors
        error_msgs = []
        for err in e.errors():
            msg = err["msg"]
            if "Value error," in msg:
                msg = msg.replace("Value error, ", "")
            error_msgs.append(msg)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="; ".join(error_msgs)
        )
    except ValueError as e:
        # Value errors (e.g., invalid enum values)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        # Log unexpected errors
        error_msg = str(e)
        # Clean any format placeholders that might cause logging issues
        if "{" in error_msg and "}" in error_msg:
            error_msg = error_msg.replace("{", "{{").replace("}", "}}")

        logger.error(
            f"Unexpected error in legacy_invite_org_user: {error_msg}",
            exc_info=e,
            extra={
                "organization_id": organization_id,
                "email": payload.email,
                "role": payload.role,
                "error_type": type(e).__name__,
            },
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create invitation. Please try again later.",
        )

    # Convert to legacy response format
    # Old framework returns OrgUserInviteResponse
    legacy_response = {
        "success": True,
        "message": "User invited to organization successfully",
        "data": {
            "id": result.id,
            "name": result.email.split("@")[0],  # Generate name from email
            "email": result.email,
            "organization_id": result.organization_id,
            "status": map_status_to_legacy(result.status),
            "role": map_role_to_legacy(result.role),
            "permissions": map_permissions_to_legacy(result.permissions)
            if hasattr(result, "permissions")
            else None,
            "created_at": result.created_at,  # Already a string from DTO
            "updated_at": None,  # Not available in invitation response
        },
    }

    return legacy_response


@router.put(
    "/users/{user_id}/activate", response_model=LegacySuccessResponse, deprecated=True
)
async def legacy_activate_org_user(
    user_id: int,
    current_user: CurrentUser = Depends(require_admin),
    activate_use_case=Depends(activate_org_user_use_case),
):
    """
    Legacy activate organization user endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/org-users/{user_id}/activate
    """
    logger.warning(
        f"Legacy API called: PUT /api/v1/admin/organizations/users/{user_id}/activate - "
        f"Please migrate to POST /api/v1/org-users/{user_id}/activate"
    )

    # Import here to avoid circular dependency
    from app.application.org_users.dto.request import ActivateOrgUserDTO

    # Create activation request with default reason
    activate_request = ActivateOrgUserDTO(reason="Activated via legacy API")

    # Call new API - catch errors to provide better messages for invitations
    try:
        result = await activate_use_case.execute(
            org_user_id=user_id,
            payload=activate_request,
            actor_id=current_user.id,
        )
    except ValueError as e:
        error_msg = str(e)
        # Check if the error is about user not found
        if "not found" in error_msg.lower():
            # Check if this might be an invitation ID
            # Since invitations are shown in the user list with their invitation IDs,
            # provide a helpful error message
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Org user with ID {user_id} not found. If this is an invitation ID, invitations must be accepted first before they can be activated. Please use the accept invitation endpoint (POST /api/v1/org-users/invite/accept) to create the user account first.",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg,
        )

    # Convert to legacy response format
    # Old framework returns OrgUserResponse
    legacy_response = {
        "success": True,
        "message": "User activated successfully",
        "data": {
            "id": result.id,
            "name": result.name if hasattr(result, "name") else result.email,
            "email": result.email,
            "organization_id": result.organization_id,
            "status": map_status_to_legacy(result.status),
            "role": map_role_to_legacy(result.role),
            "permissions": map_permissions_to_legacy(result.permissions)
            if hasattr(result, "permissions")
            else None,
            "created_at": safe_isoformat(
                result.created_at if hasattr(result, "created_at") else None
            ),
            "updated_at": safe_isoformat(
                result.updated_at if hasattr(result, "updated_at") else None
            ),
        },
    }

    return legacy_response


@router.put(
    "/users/{user_id}/deactivate", response_model=LegacySuccessResponse, deprecated=True
)
async def legacy_deactivate_org_user(
    user_id: int,
    current_user: CurrentUser = Depends(require_superadmin),
    deactivate_use_case=Depends(deactivate_org_user_use_case),
):
    """
    Legacy deactivate organization user endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/org-users/{user_id}/deactivate
    """
    logger.warning(
        f"Legacy API called: PUT /api/v1/admin/organizations/users/{user_id}/deactivate - "
        f"Please migrate to POST /api/v1/org-users/{user_id}/deactivate"
    )

    # Import here to avoid circular dependency
    from app.application.org_users.dto.request import DeactivateOrgUserDTO

    # Create deactivation request with default reason
    deactivate_request = DeactivateOrgUserDTO(reason="Deactivated via legacy API")

    # Call new API
    result = await deactivate_use_case.execute(
        org_user_id=user_id,
        payload=deactivate_request,
        actor_id=current_user.id,
    )

    # Convert to legacy response format
    # Old framework returns OrgUserResponse
    legacy_response = {
        "success": True,
        "message": "User deactivated successfully",
        "data": {
            "id": result.id,
            "name": result.name if hasattr(result, "name") else result.email,
            "email": result.email,
            "organization_id": result.organization_id,
            "status": map_status_to_legacy(result.status),
            "role": map_role_to_legacy(result.role),
            "permissions": map_permissions_to_legacy(result.permissions)
            if hasattr(result, "permissions")
            else None,
            "created_at": safe_isoformat(
                result.created_at if hasattr(result, "created_at") else None
            ),
            "updated_at": safe_isoformat(
                result.updated_at if hasattr(result, "updated_at") else None
            ),
        },
    }

    return legacy_response


@router.post("/verify-invite", response_model=LegacySuccessResponse, deprecated=True)
async def legacy_verify_invitation(
    request: LegacyVerifyInviteRequest,
    use_case=Depends(verify_invitation_use_case),
    settings=Depends(get_settings_dependency),
):
    """
    Legacy verify invitation endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/org-users/invite/verify
    """
    logger.warning(
        "Legacy API called: POST /api/v1/admin/organizations/verify-invite - "
        "Please migrate to POST /api/v1/org-users/invite/verify"
    )

    from app.application.org_users.dto.request.invite import VerifyInvitationDTO

    try:
        # Convert legacy request to new format
        new_payload = VerifyInvitationDTO(
            token=request.token,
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
        result = await use_case.execute(
            dto=new_payload,
            base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
        )
    except Exception as e:
        from app.core.exceptions import AppException

        if isinstance(e, AppException):
            raise e
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if not result.valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.message or "Invalid token",
        )

    # Convert to legacy response format
    # Old framework returns VerifyInviteResponse
    legacy_response = {
        "success": True,
        "message": result.message
        if hasattr(result, "message")
        else "Invitation verified successfully",
        "data": {
            "email": result.invitation.email if result.invitation else None,
            "role": result.invitation.role if result.invitation else None,
            "organization_id": result.invitation.organization_id
            if result.invitation
            else None,
            "organization_name": result.invitation.organization_name
            if result.invitation
            else None,
            "invited_by": result.invitation.invited_by if result.invitation else None,
            "expires_at": safe_isoformat(result.invitation.expires_at)
            if result.invitation
            and hasattr(result.invitation, "expires_at")
            and result.invitation.expires_at
            else None,
            "is_valid": result.valid,
        },
    }

    return legacy_response


@router.put(
    "/users/{user_id}/change-role",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_change_org_user_role(
    user_id: int,
    role_data: LegacyOrgUserChangeRoleRequest,
    current_user: CurrentUser = Depends(require_superadmin),
):
    """
    Legacy change organization user role endpoint.

     DEPRECATED: This endpoint is deprecated. Please use:
    PATCH /api/v1/admin-users/org-users/{user_id}/role
    """
    logger.warning(
        f"Legacy API called: PUT /api/v1/admin/organizations/users/{user_id}/change-role - "
        f"Please migrate to PATCH /api/v1/admin-users/org-users/{user_id}/role"
    )

    # Import here to avoid circular dependency
    from app.presentation.v1.admin_users.dependencies import set_org_user_role_use_case
    from app.application.org_users.dto.request.role_management import UserRoleUpdateDTO

    try:
        # Create request with default reason
        role_update = UserRoleUpdateDTO(
            role=role_data.role,
            reason="Role changed via legacy API",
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
    use_case = set_org_user_role_use_case()
    result = await use_case.execute(user_id, role_update)

    # Convert to legacy response format
    # Old framework returns OrgUserResponse
    legacy_response = {
        "success": True,
        "message": "User role changed successfully",
        "data": {
            "id": result.user_id,
            "name": result.name
            if hasattr(result, "name")
            else result.email
            if hasattr(result, "email")
            else None,
            "email": result.email if hasattr(result, "email") else None,
            "organization_id": result.organization_id
            if hasattr(result, "organization_id")
            else None,
            "status": map_status_to_legacy(result.status)
            if hasattr(result, "status")
            else None,
            "role": map_role_to_legacy(result.current_role),
            "permissions": map_permissions_to_legacy(result.permissions)
            if hasattr(result, "permissions")
            else None,
            "created_at": safe_isoformat(
                result.created_at if hasattr(result, "created_at") else None
            ),
            "updated_at": safe_isoformat(
                result.updated_at if hasattr(result, "updated_at") else None
            ),
        },
    }

    return legacy_response


class LegacySetPasswordRequest(BaseModel):
    """Legacy set password request - matches old framework"""

    token: str
    password: str


@router.post("/set-password", response_model=LegacySuccessResponse, deprecated=True)
async def legacy_set_password(
    payload: LegacySetPasswordRequest,
    verify_uc=Depends(verify_invitation_use_case),
    accept_uc=Depends(accept_invitation_use_case),
    settings=Depends(get_settings_dependency),
):
    """
    Legacy set password endpoint.

    DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/org-users/invitations/accept

    This endpoint allows an invited user to set their password and activate their account.

    Migration notes:
    - New API requires additional fields (name, username, confirm_password)
    - New API has stronger password validation
    """
    logger.warning(
        "Legacy API called: POST /api/v1/admin/organizations/set-password - "
        "Please migrate to POST /api/v1/org-users/invitations/accept"
    )

    # Import DTOs locally
    from app.application.org_users.dto.request import (
        AcceptInvitationDTO,
        VerifyInvitationDTO,
    )
    from app.core.exceptions import AppException
    from fastapi.responses import JSONResponse

    try:
        # Verify invitation to get email
        verify_dto = VerifyInvitationDTO(token=payload.token)
        invitation_info = await verify_uc.execute(
            dto=verify_dto,
            base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
        )

        if not invitation_info.valid or not invitation_info.invitation:
            logger.error(
                "Invalid or expired invitation token",
                extra={
                    "token": payload.token[:8] + "..." if payload.token else None,
                    "valid": invitation_info.valid,
                    "invitation": bool(invitation_info.invitation),
                },
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "status": "error",
                    "code": "INVALID_INVITATION",
                    "message": "Invitation is invalid or expired",
                },
            )

        invitation = invitation_info.invitation

        # Robustly generate username/name from email
        username = "user"
        if invitation.email:
            try:
                email_parts = invitation.email.split("@")
                if email_parts and email_parts[0]:
                    username = email_parts[0]
            except Exception:
                logger.warning(
                    f"Failed to parse username from email {invitation.email}, using default"
                )

        # Ensure strict lengths for DTO validation
        # Username min 3 chars
        safe_username = username
        if len(safe_username) < 3:
            safe_username = f"{safe_username}_{'x' * (3 - len(safe_username))}"

        # Regex clean for username: alphanumeric, hyphens, underscores
        import re

        safe_username = re.sub(r"[^a-zA-Z0-9_-]", "", safe_username)
        if not safe_username or len(safe_username) < 3:
            safe_username = f"user_{payload.token[:4]}"

        # Name min 1 char
        safe_name = username if username else "User"

        logger.info(
            f"Legacy Set Password: Generated username='{safe_username}', name='{safe_name}' from email='{invitation.email}'"
        )

        # Accept invitation (which creates user)
        accept_dto = AcceptInvitationDTO(
            token=payload.token,
            password=payload.password,
            confirm_password=payload.password,
            name=safe_name,
            username=safe_username,
        )

        try:
            result = await accept_uc.execute(accept_dto)
        except AppException as e:
            logger.error(
                "Error accepting invitation: {error}",
                error=str(e),
                exc_info=True,
                extra={
                    "token": payload.token[:8] + "..." if payload.token else None,
                    "email": invitation.email,
                },
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "status": "error",
                    "code": getattr(e, "code", "ACCEPT_INVITATION_ERROR"),
                    "message": str(e),
                },
            )

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception:
        logger.error(
            "Unexpected error in legacy_set_password",
            exc_info=True,
            extra={
                "token": payload.token[:8] + "..."
                if hasattr(payload, "token") and payload.token
                else None
            },
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",
            },
        )

    # Convert to legacy response format
    try:
        user_data = result.user
        legacy_response = {
            "success": True,
            "message": "Password set successfully",
            "data": {
                "id": user_data["id"],
                "name": user_data["name"],
                "email": user_data["email"],
                "organization_id": user_data["organization_id"],
                "status": map_status_to_legacy(user_data["status"]),
                "role": map_role_to_legacy(user_data["role"]),
                "permissions": map_permissions_to_legacy(user_data.get("permissions")),
                "message": "Password set successfully and account activated",
            },
        }
        return JSONResponse(
            content=legacy_response, status_code=status.HTTP_201_CREATED
        )
    except Exception:
        logger.error(
            "Error formatting legacy response",
            exc_info=True,
            extra={
                "user_id": user_data.get("id") if user_data else None,
                "email": user_data.get("email") if user_data else None,
            },
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "code": "RESPONSE_FORMAT_ERROR",
                "message": "Error processing your request",
            },
        )


@router.get(
    "/{organization_id}/invitations",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_list_invitations(
    organization_id: int,
    current_user: CurrentUser = Depends(require_admin),
    settings=Depends(get_settings_dependency),
):
    """
    Legacy list invitations endpoint.

    DEPRECATED: This endpoint is deprecated. Please use:
    GET /api/v1/org-users/invitations

    Migration notes:
    - Endpoint moved to org-users module
    - No organization_id parameter needed in new API (uses current user's org)
    """
    logger.warning(
        f"Legacy API called: GET /api/v1/admin/organizations/{organization_id}/invitations - "
        f"Please migrate to GET /api/v1/org-users/invitations"
    )

    # Import here to avoid circular dependency
    from app.presentation.v1.org_users.dependencies import list_invitations_use_case

    try:
        # Execute list invitations use case
        invitations = await list_invitations_use_case.execute(
            organization_id=organization_id,
            base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
        )

        # Convert to legacy response format
        legacy_invitations = []
        for invitation in invitations:
            legacy_invitation = {
                "invitation_id": invitation.id,
                "email": invitation.email,
                "role": invitation.role,
                "permissions": invitation.permissions,
                "status": invitation.status,
                "expires_at": safe_isoformat(invitation.expires_at),
                "created_at": safe_isoformat(invitation.created_at),
                "invite_link": invitation.invite_link,
            }
            legacy_invitations.append(legacy_invitation)

        legacy_response = LegacySuccessResponse(
            success=True,
            message="Invitations retrieved successfully",
            data={
                "invitations": legacy_invitations,
                "total": len(legacy_invitations),
            },
        )

        return legacy_response

    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        logger.exception(f"Failed to list invitations: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve invitations: {str(e)}",
        )


@router.post(
    "/{organization_id}/reinvite-user",
    response_model=LegacySuccessResponse,
    deprecated=True,
)
async def legacy_reinvite_user(
    organization_id: int,
    payload: dict,
    current_user: CurrentUser = Depends(require_admin),
    settings=Depends(get_settings_dependency),
):
    """
    Legacy re-invite user endpoint.

    DEPRECATED: This endpoint is deprecated. Please use:
    POST /api/v1/org-users/invite/{invitation_id}/reinvite

    **Request Body:**
    ```json
    {
        "invitation_id": 123
    }
    ```

    Migration notes:
    - First list invitations to get invitation_id: GET /api/v1/org-users/invitations
    - Then use re-invite endpoint with the invitation_id
    """
    logger.warning(
        f"Legacy API called: POST /api/v1/admin/organizations/{organization_id}/reinvite-user - "
        f"Please migrate to POST /api/v1/org-users/invite/{{invitation_id}}/reinvite"
    )

    # Import here to avoid circular dependency
    from app.presentation.v1.org_users.dependencies import reinvite_user_use_case

    try:
        invitation_id = payload.get("invitation_id")
        if not invitation_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="invitation_id is required",
            )

        # Execute re-invite use case
        result = await reinvite_user_use_case.execute(
            invitation_id=invitation_id,
            organization_id=organization_id,
            invited_by_id=current_user.id,
            base_url=settings.EFFECTIVE_ORG_FRONTEND_URL,
        )

        # Convert to legacy response format
        legacy_response = LegacySuccessResponse(
            success=True,
            message="Invitation re-sent successfully",
            data={
                "invitation_id": result.id,
                "email": result.email,
                "role": result.role,
                "status": result.status,
                "expires_at": safe_isoformat(result.expires_at),
                "invite_link": result.invite_link,
                "created_at": safe_isoformat(result.created_at),
            },
        )

        return legacy_response

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        logger.exception(f"Failed to re-invite user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to re-invite user: {str(e)}",
        )
