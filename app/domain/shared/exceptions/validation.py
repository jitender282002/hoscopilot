from typing import Dict, Any, Optional

from .base import DomainError


class ValidationError(DomainError):
    """Domain-level validation error.

    `errors` should be a dict mapping field -> list[str] (or similar structure).
    """

    code = "validation_error"
    http_status = 422

    def __init__(
        self,
        message: str = "Validation failed",
        *,
        errors: Optional[Dict[str, Any]] = None,
        meta=None,
    ):
        super().__init__(
            message, code=self.code, http_status=self.http_status, meta=meta
        )
        # prefer explicit errors key for API-friendly shape
        self.errors = errors or {}
        # include errors into meta for convenience
        if self.errors:
            self.meta.setdefault("errors", self.errors)

    def to_dict(self):
        base = super().to_dict()
        base["error"]["errors"] = self.errors
        return base
