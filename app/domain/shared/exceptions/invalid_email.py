from app.domain.shared.exceptions.base import DomainError

class InvalidEmailError(DomainError):
    """Raised when an email address is invalid."""
    
    def __init__(self, message: str, email: str | None = None) -> None:
        meta = {"email": email} if email else None
        super().__init__(message, meta=meta)
