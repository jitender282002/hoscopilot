from .base import DomainError


class UnauthorizedError(DomainError):
    """Authentication required / invalid credentials."""

    code = "unauthorized"
    http_status = 401

    def __init__(self, message: str = "Unauthorized", *, meta=None):
        super().__init__(
            message, code=self.code, http_status=self.http_status, meta=meta
        )
