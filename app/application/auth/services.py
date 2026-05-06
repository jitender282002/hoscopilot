"""Authentication Service."""
from typing import Any


class AuthService:
    """Service for handling authentication operations."""

    def __init__(
        self,
        login_user: Any,
        refresh_token: Any,
        revoke_token: Any,
        request_password_reset: Any,
        reset_password: Any,
        terminate_other_sessions: Any,
        logger: Any,
    ):
        self.login_user_use_case = login_user
        self.refresh_token_use_case = refresh_token
        self.revoke_token_use_case = revoke_token
        self.request_password_reset_use_case = request_password_reset
        self.reset_password_use_case = reset_password
        self.terminate_other_sessions_use_case = terminate_other_sessions
        self.logger = logger

    async def login_user(self, *args: Any, **kwargs: Any) -> Any:
        return await self.login_user_use_case.execute(*args, **kwargs)

    async def refresh_token(self, *args: Any, **kwargs: Any) -> Any:
        return await self.refresh_token_use_case.execute(*args, **kwargs)

    async def revoke_token(self, *args: Any, **kwargs: Any) -> Any:
        return await self.revoke_token_use_case.execute(*args, **kwargs)

    async def request_password_reset(self, *args: Any, **kwargs: Any) -> Any:
        return await self.request_password_reset_use_case.execute(*args, **kwargs)

    async def reset_password(self, *args: Any, **kwargs: Any) -> Any:
        return await self.reset_password_use_case.execute(*args, **kwargs)

    async def terminate_other_sessions(self, *args: Any, **kwargs: Any) -> Any:
        return await self.terminate_other_sessions_use_case.execute(*args, **kwargs)
