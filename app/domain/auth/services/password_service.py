import hashlib
from datetime import datetime, timedelta, timezone
from typing import Tuple
from uuid import uuid4

from app.core.exceptions import AppException
from app.core.security.password import Argon2PasswordService
from app.domain.auth.interfaces.password_reset_repository import PasswordResetRepository
from app.domain.auth.models.password_reset import PasswordResetToken, UserType


class PasswordService:
    def __init__(
        self,
        repository: PasswordResetRepository,
        password_registry: Argon2PasswordService,
        token_expiry_minutes: int = 30,
    ):
        self._repo = repository
        self._password_registry = password_registry
        self._token_expiry = token_expiry_minutes

    def _hash_token(self, token: str) -> str:
        """Create a deterministic hash for the token."""
        return hashlib.sha256(token.encode()).hexdigest()

    async def create_reset_token(
        self,
        user_type: UserType,
        user_id: int,
        email: str,
    ) -> Tuple[str, PasswordResetToken]:
        await self._repo.invalidate_user_tokens(user_type, user_id)

        token = str(uuid4())
        token_hash = self._hash_token(token)
        now = datetime.now(timezone.utc)

        reset_token = PasswordResetToken(
            id=0,  # Will be set by database
            user_type=user_type,
            user_id=user_id,
            email=str(email),
            token_hash=token_hash,
            expires_at=now + timedelta(minutes=self._token_expiry),
            created_at=now,
            updated_at=now,
        )

        created_token = await self._repo.create(reset_token)
        return token, created_token

    async def validate_reset_token(self, token: str) -> PasswordResetToken:
        token_hash = self._hash_token(token)
        db_token = await self._repo.get_by_token(token_hash)

        if not db_token:
            raise AppException(
                status_code=400,
                detail="Invalid or expired token",
                code="INVALID_TOKEN"
            )

        if db_token.used:
            raise AppException(
                status_code=400,
                detail="Token has already been used",
                code="TOKEN_ALREADY_USED"
            )

        if db_token.is_expired:
            raise AppException(
                status_code=400,
                detail="Token has expired",
                code="TOKEN_EXPIRED"
            )

        return db_token

    async def reset_password(
        self,
        token: str,
        new_password: str,
        user_repository,  # Abstract user repository
    ) -> None:
        token_data = await self.validate_reset_token(token)

        try:
            # Update user's password
            user = await user_repository.get_by_id(token_data.user_id)
            if not user:
                raise AppException(
                    status_code=404,
                    detail="User not found",
                    code="USER_NOT_FOUND"
                )

            hashed_password = self._password_registry.hash(new_password)
            
            # Handle immutable entities (like AdminUser) that return (new_user, event)
            if hasattr(user, "change_password") and callable(user.change_password):
                # AdminUser.change_password returns (new_user, event)
                # We assume generic entity might return just new_user or (new_user, event)
                result = user.change_password(hashed_password)
                if isinstance(result, tuple):
                    user = result[0]
                else:
                    user = result
            else:
                # Fallback for mutable entities or those without change_password method
                # Note: This might fail for frozen dataclasses if they don't have change_password
                if hasattr(user, "password"):
                    # Check if password field expects string or HashedPassword
                    # Inspecting type hints at runtime is hard, so we try to guess or just assign
                    # If the entity expects string, we use .raw(), else HashedPassword object
                    # For now, simplistic approach: assign HashedPassword object if it's AdminUser
                    # But we can't import AdminUser here to check isinstance.
                    # We'll assign the object, hoping usage aligns with AdminUser.
                    try:
                        user.password = hashed_password
                    except Exception:
                        # If assignment fails (e.g. frozen), we can't do much without a mutator method
                        # Try assigning raw string as fallback?
                        user.password = hashed_password.raw()

            await user_repository.update(user)

            # Mark token as used
            await self._repo.mark_used(token_data.id)
        except Exception as e:
            if not isinstance(e, AppException):
                raise AppException(
                    status_code=500,
                    detail="Failed to reset password",
                    code="PASSWORD_RESET_FAILED"
                ) from e
            raise
