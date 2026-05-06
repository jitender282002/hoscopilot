from .base import DomainError


class ConflictError(DomainError):
    """Business conflict (e.g., duplicate resource, invalid state transition)."""

    code = "conflict"
    http_status = 409

    def __init__(self, message: str = "Conflict occurred", *, meta=None):
        super().__init__(
            message, code=self.code, http_status=self.http_status, meta=meta
        )
