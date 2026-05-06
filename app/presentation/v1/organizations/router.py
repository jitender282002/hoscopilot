from __future__ import annotations

import logging
from typing import List, Optional, TYPE_CHECKING

from fastapi import APIRouter, Depends, HTTPException, status, Query
from starlette.status import HTTP_409_CONFLICT, HTTP_404_NOT_FOUND

from app.core.auth import (
    require_admin,
)
from app.core.auth import require_permission, RequireAdminOrganizationManagement
from app.core.auth.models import CurrentUser
from app.core.permissions import Permission

# Configure logger
logger = logging.getLogger(__name__)
from app.domain.organizations.exceptions import (
    OrganizationNotFoundError,
)

if TYPE_CHECKING:
    from app.application.organizations.dto.request import (
        ActivateOrganizationDTO,
        DeactivateOrganizationDTO,
        CreateOrganizationRequest,
        OrganizationFilters,
        UpdateOrganizationRequest,
    )
    from app.application.organizations.dto.response import (
        OrganizationResponseDTO,
        OrganizationDetailResponseDTO,
    )
    from app.application.organizations.use_cases import (
        ActivateOrganization,
        DeactivateOrganization,
        CreateOrganization,
        DeleteOrganization,
        GetOrganizationById,
        ListOrganizations,
        RestoreOrganization,
        SearchOrganizations,
        UpdateOrganization,
    )


from app.application.organizations.dto.request.activate import (
    ActivateOrganizationDTO,
    DeactivateOrganizationDTO,
)
from app.application.organizations.dto.request.create import CreateOrganizationRequest
from app.application.organizations.dto.request.delete import DeleteOrganizationDTO
from app.application.organizations.dto.request.update import UpdateOrganizationRequest
from app.application.organizations.dto.request import OrganizationFilters
from app.application.organizations.dto.response.base import (
    OrganizationResponseDTO,
    OrganizationDetailResponseDTO,
)
from app.application.organizations.use_cases.create_organization import (
    CreateOrganizationUseCase as CreateOrganization,
)
from app.application.organizations.use_cases.update_organization import (
    UpdateOrganization,
)
from app.application.organizations.use_cases.delete_organization import (
    DeleteOrganization,
)
from app.application.organizations.use_cases.list_organizations import ListOrganizations
from app.application.organizations.use_cases.search_organizations import (
    SearchOrganizations,
)
from app.application.organizations.use_cases.get_organization_by_id import (
    GetOrganizationById,
)
from app.domain.organizations.exceptions import (
    OrganizationAlreadyExistsError,
    OrganizationExternalRefExistsError,
)
from app.application.organizations.use_cases.activate_organization import (
    ActivateOrganization,
)
from app.application.organizations.use_cases.deactivate_organization import (
    DeactivateOrganization,
)
from app.application.organizations.use_cases.restore_organization import (
    RestoreOrganization,
)

# Relative imports for dependencies and responses
from .dependencies import (
    create_organization_use_case,
    get_organization_by_id_use_case,
    list_organizations_use_case,
    update_organization_use_case,
    delete_organization_use_case,
    restore_organization_use_case,
    search_organizations_use_case,
    activate_organization_use_case,
    deactivate_organization_use_case,
    get_current_organization,
)

router = APIRouter(
    prefix="/organizations",
    tags=[" Organizations"],
)


@router.post(
    "/",
    response_model=OrganizationResponseDTO,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RequireAdminOrganizationManagement)],
)
async def create_organization(
    request: CreateOrganizationRequest,
    create_use_case: CreateOrganization = Depends(create_organization_use_case),
    current_user: CurrentUser = Depends(
        require_permission(Permission.ADMIN_ORGANIZATION_MANAGEMENT)
    ),
) -> OrganizationResponseDTO:
    """Create a new organization."""
    try:
        # Use current user's ID as the creator
        created_by = current_user.id
        if not created_by:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not determine current user",
            )

        org = await create_use_case.execute(request=request, actor_id=created_by)
        return OrganizationResponseDTO.model_validate(org, from_attributes=True)
    except (OrganizationAlreadyExistsError, OrganizationExternalRefExistsError) as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/me", response_model=OrganizationDetailResponseDTO)
async def get_current_organization_me(
    current_org=Depends(get_current_organization),
    current_user: CurrentUser = Depends(
        require_permission(Permission.ADMIN_ORGANIZATION_MANAGEMENT)
    ),
) -> OrganizationDetailResponseDTO:
    """Get the current authenticated organization's profile."""
    return OrganizationResponseDTO.model_validate(current_org, from_attributes=True)


@router.get(
    "/search",
    response_model=List[OrganizationResponseDTO],
    summary="Search organizations",
    description="""Search organizations with filtering and pagination.

    **Required permissions:**
    - `organizations:read`

    **Query parameters:**
    - `q`: Search query (required, min length: 1)
    - `page`: Page number (default: 1, min: 1)
    - `page_size`: Items per page (default: 20, min: 1, max: 100)
    - `status`: Filter by status (optional)
    - `created_by`: Filter by creator ID (optional)
    """,
    responses={
        200: {
            "description": "List of matching organizations",
            "model": List[OrganizationResponseDTO],
        },
        400: {"description": "Invalid query parameters"},
        401: {"description": "Unauthorized - Authentication required"},
        403: {"description": "Forbidden - Insufficient permissions"},
    },
)
async def search_organizations(
    q: str = Query(..., min_length=1, description="Search query"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Page size"),
    org_status: Optional[str] = Query(None, description="Filter by status"),
    created_by: Optional[int] = Query(None, description="Filter by creator ID"),
    search_use_case: SearchOrganizations = Depends(search_organizations_use_case),
    current_user: CurrentUser = Depends(require_permission(Permission.ORG_READ)),
) -> List[OrganizationResponseDTO]:
    """Search organizations."""
    skip = (page - 1) * page_size

    # Build filters
    filters = OrganizationFilters(
        status=org_status,
        created_by=created_by,
    )

    orgs = await search_use_case.execute(
        query=q,
        skip=skip,
        limit=page_size,
        filters=filters,
    )
    return [
        OrganizationResponseDTO.model_validate(org, from_attributes=True)
        for org in orgs
    ]


@router.get("/{organization_id}", response_model=OrganizationDetailResponseDTO)
async def get_organization(
    organization_id: int,
    get_use_case: GetOrganizationById = Depends(get_organization_by_id_use_case),
    current_user: CurrentUser = Depends(require_admin),
) -> OrganizationDetailResponseDTO:
    """Get organization by ID."""
    org = await get_use_case.execute(organization_id)
    return OrganizationResponseDTO.model_validate(org, from_attributes=True)


@router.get("/", response_model=List[OrganizationResponseDTO])
async def list_organizations(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Page size"),
    search: Optional[str] = Query(None, description="Search term"),
    include_deleted: Optional[bool] = Query(
        False, description="Include deleted organizations"
    ),
    status: Optional[str] = Query(None, description="Filter by status"),
    list_use_case: ListOrganizations = Depends(list_organizations_use_case),
    current_user: CurrentUser = Depends(require_admin),
) -> List[OrganizationResponseDTO]:
    """List organizations."""
    skip = (page - 1) * page_size
    orgs, total = await list_use_case.execute(
        skip=skip,
        limit=page_size,
        include_deleted=include_deleted,
        status=status,
    )
    return [
        OrganizationResponseDTO.model_validate(org, from_attributes=True)
        for org in orgs
    ]


@router.put(
    "/{organization_id}",
    response_model=OrganizationResponseDTO,
    dependencies=[Depends(RequireAdminOrganizationManagement)],
)
async def update_organization(
    organization_id: int,
    request: UpdateOrganizationRequest,
    update_use_case: UpdateOrganization = Depends(update_organization_use_case),
    current_user: CurrentUser = Depends(
        require_permission(Permission.ADMIN_ORGANIZATION_MANAGEMENT)
    ),
) -> OrganizationResponseDTO:
    """Update organization."""
    try:
        # Use current user's ID as the actor for audit trail
        actor_id = current_user.id
        if not actor_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not determine current user",
            )

        updated_org = await update_use_case.execute(
            organization_id=organization_id,
            request=request,
            actor_id=actor_id,
        )
        return OrganizationResponseDTO.model_validate(updated_org, from_attributes=True)
    except (OrganizationNotFoundError, OrganizationExternalRefExistsError) as e:
        status_code = (
            HTTP_404_NOT_FOUND
            if isinstance(e, OrganizationNotFoundError)
            else HTTP_409_CONFLICT
        )
        raise HTTPException(
            status_code=status_code,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.delete(
    "/{organization_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(RequireAdminOrganizationManagement)],
)
async def delete_organization(
    organization_id: int,
    request: DeleteOrganizationDTO,
    delete_use_case: DeleteOrganization = Depends(delete_organization_use_case),
    current_user: CurrentUser = Depends(
        require_permission(Permission.ADMIN_ORGANIZATION_MANAGEMENT)
    ),
) -> None:
    """Delete organization.

    This endpoint performs a soft delete of the organization, marking it as deleted
    while preserving the data in the database.
    """
    # Use current user's ID as the actor for audit trail
    actor_id = current_user.id
    if not actor_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not determine current user",
        )

    try:
        success = await delete_use_case.execute(
            request=request,
            organization_id=organization_id,
            actor_id=actor_id,
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Organization with ID {organization_id} not found or could not be deleted",
            )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/{organization_id}/restore",
    response_model=OrganizationResponseDTO,
    dependencies=[Depends(RequireAdminOrganizationManagement)],
)
async def restore_organization(
    organization_id: int,
    restore_use_case: RestoreOrganization = Depends(restore_organization_use_case),
    current_user: CurrentUser = Depends(
        require_permission(Permission.ADMIN_ORGANIZATION_MANAGEMENT)
    ),
) -> OrganizationResponseDTO:
    """Restore a soft-deleted organization."""
    try:
        # Use current user's ID as the actor for audit trail
        actor_id = current_user.id
        if not actor_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not determine current user",
            )

        result = await restore_use_case.execute(
            organization_id=organization_id,
            actor_id=actor_id,
        )
        return result
    except OrganizationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


# Endpoints will use updated use cases which now rely on is_active for activation/deactivation.
@router.post(
    "/{organization_id}/activate",
    response_model=OrganizationResponseDTO,
    dependencies=[Depends(RequireAdminOrganizationManagement)],
)
async def activate_organization(
    organization_id: int,
    request: ActivateOrganizationDTO,
    activate_use_case: ActivateOrganization = Depends(activate_organization_use_case),
    current_user: CurrentUser = Depends(
        require_permission(Permission.ADMIN_ORGANIZATION_MANAGEMENT)
    ),
) -> OrganizationResponseDTO:
    """Activate organization."""
    try:
        # Use current user's ID as the actor for audit trail
        actor_id = current_user.id
        if not actor_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not determine current user",
            )

        activated_org = await activate_use_case.execute(
            request=request,
            organization_id=organization_id,
            actor_id=actor_id,
        )
        return OrganizationResponseDTO.model_validate(
            activated_org, from_attributes=True
        )
    except OrganizationNotFoundError as e:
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
    "/{organization_id}/deactivate",
    response_model=OrganizationResponseDTO,
    dependencies=[Depends(RequireAdminOrganizationManagement)],
)
async def deactivate_organization(
    organization_id: int,
    request: DeactivateOrganizationDTO,
    deactivate_use_case: DeactivateOrganization = Depends(
        deactivate_organization_use_case
    ),
    current_user: CurrentUser = Depends(
        require_permission(Permission.ADMIN_ORGANIZATION_MANAGEMENT)
    ),
) -> OrganizationResponseDTO:
    """Deactivate organization."""
    try:
        # Use current user's ID as the actor for audit trail
        actor_id = current_user.id
        if not actor_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not determine current user",
            )

        deactivated_org = await deactivate_use_case.execute(
            request=request,
            organization_id=organization_id,
            actor_id=actor_id,
        )
        return OrganizationResponseDTO.model_validate(
            deactivated_org, from_attributes=True
        )
    except OrganizationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.detail if isinstance(e.detail, dict) else str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
