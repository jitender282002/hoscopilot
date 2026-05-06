from .base import DomainError


class BadRequestError(DomainError):
    """Generic domain bad request (maps to HTTP 400)."""

    code = "bad_request"
    http_status = 400

    def __init__(self, message: str = "Bad request", *, meta=None):
        super().__init__(
            message, code=self.code, http_status=self.http_status, meta=meta
        )
