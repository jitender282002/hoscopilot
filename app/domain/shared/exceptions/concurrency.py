from .base import DomainError


class ConcurrentModificationError(DomainError):
    """Optimistic concurrency / version mismatch (e.g., ETag, version column)."""

    code = "concurrent_modification"
    http_status = 409

    def __init__(self, message: str = "Concurrent modification detected", *, meta=None):
        super().__init__(
            message, code=self.code, http_status=self.http_status, meta=meta
        )
