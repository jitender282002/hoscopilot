from app.application.org_users.dto.response.base import OrgUserBaseDTO
from app.domain.org_users.entities import OrgUser


def map_entity_to_response(entity: OrgUser) -> OrgUserBaseDTO:
    return OrgUserBaseDTO(
        id=entity.id,
        name=entity.name,
        email=str(entity.email),
        username=str(entity.username),
        role=entity.role,
        permissions=entity.permissions,
        status=entity.status,
        is_active=entity.is_active,
        organization_id=entity.organization_id,
        last_login_at=entity.last_login_at,
        profile_photo_url=entity.profile_photo_url,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
