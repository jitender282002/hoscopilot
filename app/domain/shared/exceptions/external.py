from .base import DomainError


class ExternalServiceError(DomainError):
    """When a downstream/external dependency fails in a domain context.

    Suggests a 5xx mapping at the API layer (502/503).
    """

    code = "external_service_error"
    http_status = 502

    def __init__(self, message: str = "External service error", *, meta=None):
        super().__init__(
            message, code=self.code, http_status=self.http_status, meta=meta
        )
