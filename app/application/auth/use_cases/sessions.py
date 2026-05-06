"""Session management use cases."""
from typing import Any


class TerminateOtherSessionsUseCase:
    """Use case for terminating other user sessions."""

    def __init__(self, security_service: Any, logger: Any):
        self.security_service = security_service
        self.logger = logger

    async def execute(self, *args, **kwargs):
        raise NotImplementedError("TerminateOtherSessionsUseCase is not implemented")
