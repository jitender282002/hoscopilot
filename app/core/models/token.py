from __future__ import annotations

from enum import StrEnum
from typing import Optional, Literal

from pydantic import BaseModel

from app.domain.enums import AdminRoleEnum


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"
    PASSWORD_RESET = "password_reset"


class TokenPayload(BaseModel):
    sub: str  # user ID
    email: str
    role: str
    user_type: str  # 'admin' or 'org_user'
    org_id: Optional[int] = None
    jti: Optional[str] = None  # JWT ID for token tracking
    type: Literal["access", "refresh", "password_reset"] = "access"
    exp: int
    iat: Optional[int] = None
    iss: Optional[str] = None  # issuer
    aud: Optional[str] = None  # audience
    nbf: Optional[int] = None  # not before

    @property
    def user_id(self) -> int:
        return int(self.sub)

    @property
    def is_superadmin(self) -> bool:
        return self.role == AdminRoleEnum.SUPERADMIN.value

    @property
    def is_admin(self) -> bool:
        return self.role in {AdminRoleEnum.SUPERADMIN.value, AdminRoleEnum.ADMIN.value}
