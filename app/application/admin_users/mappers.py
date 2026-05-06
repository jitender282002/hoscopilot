from app.application.admin_users.dto.response.base import AdminBaseDTO
from app.domain.admin_users.entities import AdminUser


def map_entity_to_response(entity: AdminUser) -> AdminBaseDTO:
    return AdminBaseDTO(
        id=entity.id,
        name=entity.name,
        email=str(entity.email),
        username=str(entity.username),
        is_active=entity.is_active,
        role=entity.role,
        last_login_at=entity.last_login_at,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
