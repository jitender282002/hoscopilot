from .base import DomainError


class NotFoundError(DomainError):
    """Resource not found in the domain."""

    code = "not_found"
    http_status = 404

    def __init__(self, message: str = "Resource not found", *, meta=None):
        super().__init__(
            message, code=self.code, http_status=self.http_status, meta=meta
        )
