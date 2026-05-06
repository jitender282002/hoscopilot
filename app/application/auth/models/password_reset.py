from pydantic import BaseModel, EmailStr, field_validator

from app.domain.auth.models.password_reset import UserType


class PasswordResetRequest(BaseModel):
    email: EmailStr
    user_type: UserType


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str
    confirm_password: str

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v, info, **kwargs):
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("passwords do not match")
        return v
