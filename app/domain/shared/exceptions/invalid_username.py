from app.domain.shared.exceptions.base import DomainError

class InvalidUsernameError(DomainError):
    """Raised when a username is invalid."""
    code = "invalid_username"
    
    def __init__(self, message: str = "Invalid username") -> None:
        self.message = message
        super().__init__(self.message)
