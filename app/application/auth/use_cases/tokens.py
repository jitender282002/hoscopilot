"""Token related use cases."""
from typing import Any


class RefreshTokenUseCase:
    """Use case for refreshing authentication tokens."""

    def __init__(self, user_repository: Any, security_service: Any, logger: Any):
        self.user_repository = user_repository
        self.security_service = security_service
        self.logger = logger

    async def execute(self, *args, **kwargs):
        raise NotImplementedError("RefreshTokenUseCase is not implemented")


class RevokeTokenUseCase:
    """Use case for revoking authentication tokens."""

    def __init__(self, security_service: Any, logger: Any):
        self.security_service = security_service
        self.logger = logger

    async def execute(self, *args, **kwargs):
        raise NotImplementedError("RevokeTokenUseCase is not implemented")
