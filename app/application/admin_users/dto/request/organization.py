from pydantic import BaseModel


class AssignOrganizationDTO(BaseModel):
    organization_id: int
