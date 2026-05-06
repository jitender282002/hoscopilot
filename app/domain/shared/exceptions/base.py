from __future__ import annotations

from typing import Any, Dict, Optional

from app.core.exceptions import AppException


class DomainError(AppException):
    """Base class for domain-level errors.

    Attributes:
        message: human-readable message.
        code: a short machine-friendly error code (kebab-case or snake_case).
        http_status: suggested HTTP status code for API mapping.
        meta: optional extra details (e.g., {'field': 'email', 'constraint': 'uq_admin_email'}).
    """

    code: str = "domain_error"
    http_status: int = 400

    def __init__(
        self,
        message: Optional[str] = None,
        *,
        code: Optional[str] = None,
        http_status: Optional[int] = None,
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.message = message or self.__class__.__name__.replace("Error", "").replace(
            "_", " "
        )
        if code:
            self.code = code
        if http_status:
            self.http_status = http_status
        self.meta = meta or {}

        super().__init__(
            status_code=self.http_status,
            detail=self.message,
            code=self.code,
            meta=self.meta
        )

    def to_dict(self) -> Dict[str, Any]:
        """Return structured payload useful for API responses and logs."""
        return {
            "error": {
                "type": self.__class__.__name__,
                "code": self.code,
                "message": self.message,
                "meta": self.meta,
            }
        }

    def with_meta(self, **meta: Any) -> "DomainError":
        """Return same exception instance after updating meta (fluent helper)."""
        self.meta.update(meta)
        return self

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(code={self.code!r}, message={self.message!r}, http_status={self.http_status}, meta={self.meta})"
