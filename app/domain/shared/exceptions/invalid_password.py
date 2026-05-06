from app.domain.shared.exceptions.base import DomainError

class InvalidPasswordError(DomainError):
    """Raised when a password fails validation."""
    
    def __init__(self, message: str = "Invalid password") -> None:
        self.message = message
        super().__init__(self.message)
