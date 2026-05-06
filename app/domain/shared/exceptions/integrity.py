from .base import DomainError


class DomainIntegrityError(DomainError):
    """Generic domain integrity error; used when infra detects constraint violations
    that should be surfaced as domain-level errors.

    Note: name chosen to avoid conflict with SQLAlchemy's IntegrityError.
    """

    code = "integrity_error"
    http_status = 409

    def __init__(self, message: str = "Integrity constraint violated", *, meta=None):
        super().__init__(
            message, code=self.code, http_status=self.http_status, meta=meta
        )
