from app.application.organizations.dto.response.base import OrganizationBaseDTO
from app.domain.organizations.entities import Organization


def map_entity_to_response(entity: Organization) -> OrganizationBaseDTO:
    """Map Organization entity to response DTO."""
    return OrganizationBaseDTO(
        id=entity.id,
        name=entity.name,
        external_ref=entity.external_ref,
        status=entity.status,
        created_by=entity.created_by,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
        deleted_at=entity.deleted_at,
    )
