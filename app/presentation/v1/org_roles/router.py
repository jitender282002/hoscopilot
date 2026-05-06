from fastapi import APIRouter, Depends, Query, HTTPException, status

from app.application.org_roles.dto.request import CreateOrgRoleDTO, UpdateOrgRoleDTO
from app.application.org_roles.dto.response import OrgRoleResponseDTO
from app.core.auth import require_admin_auto
from .dependencies import (
    list_org_roles_use_case,
    get_org_role_use_case,
    create_org_role_use_case,
    update_org_role_use_case,
    delete_org_role_use_case,
)

router = APIRouter(
    prefix="/org-roles",
    tags=["Organization Roles"],
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
    },
)


@router.get(
    "",
    response_model=list[OrgRoleResponseDTO],
    dependencies=[Depends(require_admin_auto)],
)
async def list_org_roles(
    organization_id: int = Query(..., description="Organization ID"),
    use_case=Depends(list_org_roles_use_case),
) -> list[OrgRoleResponseDTO]:
    return await use_case.execute(organization_id)


@router.get(
    "/{role_id}",
    response_model=OrgRoleResponseDTO,
    dependencies=[Depends(require_admin_auto)],
)
async def get_org_role(
    role_id: int, use_case=Depends(get_org_role_use_case)
) -> OrgRoleResponseDTO:
    try:
        return await use_case.execute(role_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post(
    "",
    response_model=OrgRoleResponseDTO,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin_auto)],
)
async def create_org_role(
    payload: CreateOrgRoleDTO, use_case=Depends(create_org_role_use_case)
) -> OrgRoleResponseDTO:
    try:
        return await use_case.execute(payload)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch(
    "/{role_id}",
    response_model=OrgRoleResponseDTO,
    dependencies=[Depends(require_admin_auto)],
)
async def update_org_role(
    role_id: int,
    payload: UpdateOrgRoleDTO,
    use_case=Depends(update_org_role_use_case),
) -> OrgRoleResponseDTO:
    try:
        return await use_case.execute(role_id, payload)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete(
    "/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin_auto)],
)
async def delete_org_role(
    role_id: int, use_case=Depends(delete_org_role_use_case)
) -> None:
    try:
        await use_case.execute(role_id)
        return None
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
