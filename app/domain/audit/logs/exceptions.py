"""Audit log exceptions."""


class AuditLogError(Exception):
    """Base exception for audit log errors."""
    pass


class AuditLogCheckError(AuditLogError):
    """Error when checking audit logs."""
    pass


class AuditLogValidationError(AuditLogError):
    """Error when validating audit log data."""
    pass


class AuditLogTransientError(AuditLogError):
    """Transient error that may succeed on retry."""
    pass


class AuditLogCleanupError(AuditLogError):
    """Error during audit log cleanup."""
    pass


class AuditLogCreationError(AuditLogError):
    """Error when creating audit logs."""
    pass


class AuditLogNotFoundError(AuditLogError):
    """Error when audit log is not found."""
    pass


class AuditLogAccessDeniedError(AuditLogError):
    """Error when access to audit log is denied."""
    pass


class AuditLogSearchError(AuditLogError):
    """Error when searching audit logs."""
    pass


class AuditLogArchivalError(AuditLogError):
    """Error during audit log archival."""
    pass


class AuditLogPurgeError(AuditLogError):
    """Error during audit log purge."""
    pass


class AuditLogExportError(AuditLogError):
    """Error during audit log export."""
    pass
