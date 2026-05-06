from .base import DomainError


class ForbiddenError(DomainError):
    """Authenticated but not allowed to perform the action."""

    code = "forbidden"
    http_status = 403

    def __init__(self, message: str = "Forbidden", *, meta=None):
        super().__init__(
            message, code=self.code, http_status=self.http_status, meta=meta
        )
