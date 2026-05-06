from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security.password import Argon2PasswordService
from app.domain.auth.services.password_service import PasswordService
from app.infrastructure.db.repositories.auth.password_reset_repository import SQLAlchemyPasswordResetRepository
from app.infrastructure.db.session import get_db_session as get_db


def get_password_registry():
    return Argon2PasswordService

async def get_password_reset_repository(
    session: AsyncSession = Depends(get_db)
) -> SQLAlchemyPasswordResetRepository:
    return SQLAlchemyPasswordResetRepository(session)

async def get_password_service(
    repository: SQLAlchemyPasswordResetRepository = Depends(get_password_reset_repository),
    password_registry = Depends(get_password_registry),
) -> PasswordService:
    return PasswordService(
        repository=repository,
        password_registry=password_registry,
        token_expiry_minutes=30
    )
