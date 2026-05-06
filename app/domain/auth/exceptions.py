"""Authentication exceptions."""


from fastapi import status

from app.core.exceptions import AppException


class AuthenticationError(AppException):
    """Base authentication error."""
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "authentication_error"

    def __init__(self, detail: str = "Authentication failed", **meta):
        super().__init__(status_code=self.status_code, detail=detail, code=self.code, meta=meta)


class InvalidCredentialsError(AuthenticationError):
    """Raised when invalid credentials are provided."""
    code = "invalid_credentials"

    def __init__(self):
        super().__init__("Invalid credentials")


class InactiveUserError(AuthenticationError):
    """Raised when trying to authenticate an inactive user."""
    status_code = status.HTTP_403_FORBIDDEN
    code = "inactive_user"

    def __init__(self):
        super().__init__("Account is deactivated")


class AccountLockedError(AuthenticationError):
    """Raised when an account is locked due to too many failed attempts."""
    status_code = status.HTTP_403_FORBIDDEN
    code = "account_locked"

    def __init__(self):
        super().__init__("Account is locked")


class InvalidTokenError(AuthenticationError):
    """Raised when an invalid token is provided."""
    code = "invalid_token"

    def __init__(self, detail: str = "Invalid token"):
        super().__init__(detail)


class TokenExpiredError(InvalidTokenError):
    """Raised when a token has expired."""
    code = "token_expired"

    def __init__(self):
        super().__init__("Token has expired")


class TokenRevokedError(InvalidTokenError):
    """Raised when a token has been revoked."""
    code = "token_revoked"

    def __init__(self):
        super().__init__("Token has been revoked")


class TooManyFailedAttemptsError(AuthenticationError):
    """Raised when there are too many failed login attempts."""
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    code = "too_many_failed_attempts"

    def __init__(self, retry_after: int):
        super().__init__(
            f"Too many failed login attempts. Try again in {retry_after} seconds.",
            retry_after=retry_after
        )

