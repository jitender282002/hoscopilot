from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncIterator
from typing import Optional

from sqlalchemy import select, update, delete, and_, not_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException, TokenError
from app.domain.auth.interfaces.password_reset_repository import PasswordResetRepository
from app.domain.auth.models.password_reset import PasswordResetToken, UserType
from app.domain.auth.events import (
    PasswordResetTokenCreated,
    PasswordResetTokenUsed,
    PasswordResetTokensInvalidated,
    ExpiredTokensCleaned,
)
from app.infrastructure.db.models.auth.password_reset_token import (
    PasswordResetToken as PasswordResetTokenModel,
)
from app.infrastructure.db.unit_of_work import UnitOfWork, get_current_session


class SQLAlchemyPasswordResetRepository(PasswordResetRepository):
    def __init__(self, unit_of_work: UnitOfWork):
        """Initialize repository with unit of work.

        Args:
            unit_of_work: Unit of Work for transaction and event management
        """
        self.unit_of_work = unit_of_work

    @asynccontextmanager
    async def _get_session(self) -> AsyncIterator[AsyncSession]:
        """Get session from unit of work context.

        Note: This method MUST be called within an active UoW context.
        It will raise an error if no session is available to prevent
        accidental creation of nested transactions.
        """
        session = get_current_session()
        if session:
            yield session
        else:
            raise RuntimeError(
                "Repository method called outside of Unit of Work context. "
                "All repository operations must be performed within a UoW context manager."
            )

    async def create(self, token: PasswordResetToken) -> PasswordResetToken:
        async with self._get_session() as session:
            try:
                db_token = PasswordResetTokenModel(
                    user_type=token.user_type,
                    user_id=token.user_id,
                    email=token.email,
                    token_hash=token.token_hash,
                    expires_at=token.expires_at,
                    is_used=token.is_used,
                )
                session.add(db_token)
                await session.flush()

                # Collect domain event
                self.unit_of_work.collect(
                    [
                        PasswordResetTokenCreated(
                            token_id=db_token.id,
                            user_type=db_token.user_type,
                            user_id=db_token.user_id,
                            email=db_token.email,
                            expires_at=db_token.expires_at,
                        )
                    ]
                )

                # Return token with database-generated ID
                return PasswordResetToken(
                    id=db_token.id,
                    user_type=db_token.user_type,
                    user_id=db_token.user_id,
                    email=db_token.email,
                    token_hash=db_token.token_hash,
                    expires_at=db_token.expires_at,
                    used_at=db_token.used_at,
                    is_used=db_token.is_used,
                    created_at=db_token.created_at,
                    updated_at=db_token.updated_at,
                )
            except SQLAlchemyError as e:
                raise AppException(
                    status_code=500,
                    detail="Failed to create password reset token",
                    code="PASSWORD_RESET_TOKEN_CREATION_FAILED",
                ) from e

    async def get_by_token(self, token_hash: str) -> Optional[PasswordResetToken]:
        async with self._get_session() as session:
            try:
                result = await session.execute(
                    select(PasswordResetTokenModel)
                    .where(PasswordResetTokenModel.token_hash == token_hash)
                    .where(PasswordResetTokenModel.is_used.is_(False))
                )
                db_token = result.scalars().first()
                if not db_token:
                    return None

                return PasswordResetToken(
                    id=db_token.id,
                    user_type=db_token.user_type,
                    user_id=db_token.user_id,
                    email=db_token.email,
                    token_hash=db_token.token_hash,
                    expires_at=db_token.expires_at,
                    used_at=db_token.used_at,
                    is_used=db_token.is_used,
                    created_at=db_token.created_at,
                    updated_at=db_token.updated_at,
                )
            except SQLAlchemyError as e:
                raise AppException(
                    status_code=500,
                    detail="Failed to retrieve password reset token",
                    code="PASSWORD_RESET_TOKEN_RETRIEVAL_FAILED",
                ) from e

    async def mark_used(self, token_id: int) -> None:
        async with self._get_session() as session:
            try:
                # Use returning to get the data needed for the event
                stmt = (
                    update(PasswordResetTokenModel)
                    .where(PasswordResetTokenModel.id == token_id)
                    .values(
                        used_at=datetime.now(timezone.utc),
                        is_used=True,
                        updated_at=datetime.now(timezone.utc),
                    )
                    .returning(PasswordResetTokenModel)
                )

                result = await session.execute(stmt)
                updated_token = result.scalar_one_or_none()

                if not updated_token:
                    raise TokenError("Token not found")

                # Collect domain event
                self.unit_of_work.collect(
                    [
                        PasswordResetTokenUsed(
                            token_id=updated_token.id,
                            user_type=updated_token.user_type,
                            user_id=updated_token.user_id,
                        )
                    ]
                )

            except SQLAlchemyError as e:
                raise AppException(
                    status_code=500,
                    detail="Failed to mark token as used",
                    code="TOKEN_UPDATE_FAILED",
                ) from e

    async def invalidate_user_tokens(self, user_type: UserType, user_id: int) -> None:
        async with self._get_session() as session:
            try:
                result = await session.execute(
                    update(PasswordResetTokenModel)
                    .where(
                        and_(
                            PasswordResetTokenModel.user_type == user_type,
                            PasswordResetTokenModel.user_id == user_id,
                            PasswordResetTokenModel.is_used.is_(False),
                            PasswordResetTokenModel.expires_at
                            > datetime.now(timezone.utc),
                        )
                    )
                    .values(
                        used_at=datetime.now(timezone.utc),
                        is_used=True,
                        updated_at=datetime.now(timezone.utc),
                    )
                )

                count = result.rowcount
                if count > 0:
                    self.unit_of_work.collect(
                        [
                            PasswordResetTokensInvalidated(
                                user_type=user_type,
                                user_id=user_id,
                                count=count,
                            )
                        ]
                    )

            except SQLAlchemyError as e:
                raise AppException(
                    status_code=500,
                    detail="Failed to invalidate user tokens",
                    code="TOKEN_INVALIDATION_FAILED",
                ) from e

    async def cleanup_expired_tokens(self) -> int:
        """Delete expired tokens (cleanup job).

        Returns:
            int: Number of tokens deleted
        """
        async with self._get_session() as session:
            try:
                # Delete expired tokens in a single operation
                # We do not capture individual tokens for 'Used' events to keep cleanup efficient
                # unless specifically required. Developer logic had it, but for mass cleanup
                # we likely only need the summary event.
                # However, to match developer logic exactly, we should use returning.

                delete_stmt = (
                    delete(PasswordResetTokenModel)
                    .where(
                        and_(
                            PasswordResetTokenModel.expires_at
                            <= datetime.now(timezone.utc),
                            not_(PasswordResetTokenModel.is_used),
                        )
                    )
                    .returning(PasswordResetTokenModel)
                )

                result = await session.execute(delete_stmt)
                deleted_tokens = result.scalars().all()
                deleted_count = len(deleted_tokens)

                if deleted_count > 0:
                    # Collect individual events if needed by audit
                    # (Matching developer logic which published PasswordResetTokenUsed for each)
                    # Note: This might create many events.
                    events = [
                        PasswordResetTokenUsed(
                            token_id=t.id,
                            user_type=t.user_type,
                            user_id=t.user_id,
                        )
                        for t in deleted_tokens
                    ]

                    # Also collect summary event
                    events.append(ExpiredTokensCleaned(count=deleted_count))

                    self.unit_of_work.collect(events)

                return deleted_count
            except SQLAlchemyError as e:
                raise AppException(
                    status_code=500,
                    detail="Failed to clean up expired tokens",
                    code="TOKEN_CLEANUP_FAILED",
                ) from e
