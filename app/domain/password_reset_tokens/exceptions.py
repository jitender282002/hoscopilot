"""Exceptions for the password reset tokens module."""


class PasswordResetTokenError(Exception):
    """Base exception for password reset token errors."""

    pass


class TokenNotFoundError(PasswordResetTokenError):
    """Raised when a token is not found."""

    pass


class TokenExpiredError(PasswordResetTokenError):
    """Raised when a token has expired."""

    pass


class TokenAlreadyUsedError(PasswordResetTokenError):
    """Raised when a token has already been used."""

    pass


class InvalidTokenError(PasswordResetTokenError):
    """Raised when a token is invalid."""

    pass
