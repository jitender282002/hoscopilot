from typing import Optional

from pydantic import BaseModel

from app.domain.enums import AdminRoleEnum


class SearchUsersDTO(BaseModel):
    query: Optional[str] = None
    role: Optional[AdminRoleEnum] = None
    active_only: bool = False
    limit: int = 20
    page: int = 1

    @property
    def offset(self):
        return (self.page - 1) * self.limit
