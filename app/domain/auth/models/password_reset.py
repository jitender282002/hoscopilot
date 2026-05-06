from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, validator


class UserType(str, Enum):
    ADMIN = "admin"
    ORG_USER = "org_user"

class PasswordResetToken(BaseModel):
    id: int
    user_type: UserType
    user_id: int
    email: str
    token_hash: str
    expires_at: datetime
    used_at: Optional[datetime] = None
    is_used: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
        }

    @property
    def used(self) -> bool:
        return self.used_at is not None or self.is_used

    @property
    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) >= self.expires_at

    @property
    def is_valid(self) -> bool:
        return not self.used and not self.is_expired

    @validator('expires_at', pre=True)
    def validate_expires_at(cls, v):
        if isinstance(v, str):
            return datetime.fromisoformat(v.replace('Z', '+00:00'))
        return v
