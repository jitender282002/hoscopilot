"""Audit Enumerations

This module defines enums related to audit logging in the system, including:
- AuditTargetTypeEnum: Types of entities that can be audited
- AuditActionEnum: Types of actions that can be performed on auditable entities

When to use:
- When logging security-relevant actions in the system
- For tracking changes to important entities
- For compliance and monitoring purposes
- When implementing audit trails

Example:
    from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum

    # Log an audit event
    log_audit_event(
        action=AuditActionEnum.USER_UPDATED,
        target_type=AuditTargetTypeEnum.USER,
        target_id=user_id,
        user_id=current_user.id
    )
"""
from __future__ import annotations

from .base import BaseEnum


class AuditTargetTypeEnum(BaseEnum):
    """Types of entities that can be the target of an audit event.

    These values are used to categorize audit events by the type of entity
    that was affected by the action being audited.

    Values:
        NOTIFICATION: Audit events related to system or user notifications
        INVITATION: Audit events related to user invitations
        ORG_USER: Audit events related to organization users
        ORGANIZATION: Audit events related to organizations
        ADMIN_USER: Audit events related to admin users
        SYSTEM: System-level audit events (default)
    """

    NOTIFICATION = "notification"
    NOTIFICATION_RULE = "notification_rule"
    INVITATION = "invitation"
    ORG_USER = "org_users"
    ORGANIZATION = "organization"
    ADMIN_USER = "admin"
    ORG_ROLE = "org_role"
    EHR_INTEGRATION = "ehr_integration"
    SYSTEM_SETTING = "system_setting"
    SYSTEM = "system"

    @classmethod
    def default(cls) -> "AuditTargetTypeEnum":
        """Get the default target type for audit events.

        Returns:
            AuditTargetTypeEnum: The default target type (SYSTEM)
        """
        return cls.SYSTEM

    @classmethod
    def from_string(cls, value: str) -> "AuditTargetTypeEnum":
        """Safely convert a string to an AuditTargetTypeEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            AuditTargetTypeEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any AuditTargetTypeEnum

        Example:
            target_type = AuditTargetTypeEnum.from_string("user")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid AuditTargetTypeEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_system_target(self) -> bool:
        """Check if this is a system-level target type.

        Returns:
            bool: True if this is a system-level target, False otherwise
        """
        return self in {self.SYSTEM, self.NOTIFICATION}

    def is_user_related(self) -> bool:
        """Check if this target type is related to users.

        Returns:
            bool: True if this is a user-related target, False otherwise
        """
        return self in {self.ADMIN_USER, self.ORG_USER}


class AuditActionEnum(BaseEnum):
    """Types of actions that can be audited in the system.

    This enum categorizes all possible auditable actions in the system.
    The actions are grouped by the type of operation they represent.
    """

    # Notification actions
    NOTIFICATION_ACKNOWLEDGED = "notification_acknowledged"
    NOTIFICATION_SENT = "notification_sent"
    NOTIFICATION_FAILED = "notification_failed"

    # System actions
    CLEANUP = "cleanup"
    EXPIRED = "expired"
    MAINTENANCE_STARTED = "maintenance_started"
    MAINTENANCE_COMPLETED = "maintenance_completed"
    BACKUP = "backup"
    ERROR = "error"

    # Admin user actions
    ADMIN_PASSWORD_RESET_TRIGGERED = "admin_password_reset_triggered"
    ADMIN_CREATED = "admin_created"

    # CRUD operations
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    RESTORE = "restore"

    # Role and status changes
    ROLE_CHANGE = "role_change"
    STATUS_CHANGE = "status_change"

    # Invitation actions
    INVITE_CREATED = "invite_created"
    INVITE_RESENT = "invite_resent"
    INVITE_ACCEPTED = "invite_accepted"

    # User status changes
    USER_STATUS_CHANGE = "user_status_change"

    # Organization actions
    ORGANIZATION_STATUS_CHANGE = "organization_status_change"
    ORGANIZATION_UPDATED = "organization_updated"

    # Authentication events
    LOGIN = "login"
    LOGIN_FAILED = "login_failed"
    ADMIN_LOGIN_SUCCESS = "admin_login_success"
    ADMIN_LOGIN_FAILED = "admin_login_failed"
    AUTH_FAILURE = "auth_failure"
    SESSION_REVOKED = "session_revoked"

    # Password reset flow
    PASSWORD_RESET_REQUESTED = "password_reset_requested"
    PASSWORD_RESET_COMPLETED = "password_reset_completed"
    PASSWORD_CHANGE = "password_change"

    @classmethod
    def default(cls) -> "AuditActionEnum":
        """Get the default audit action.

        Returns:
            AuditActionEnum: The default action (READ)
        """
        return cls.READ

    @classmethod
    def from_string(cls, value: str) -> "AuditActionEnum":
        """Safely convert a string to an AuditActionEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            AuditActionEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any AuditActionEnum

        Example:
            action = AuditActionEnum.from_string("create")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid AuditActionEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_crud_operation(self) -> bool:
        """Check if this is a standard CRUD operation.

        Returns:
            bool: True if this is a CRUD operation, False otherwise
        """
        return self in {
            self.CREATE,
            self.READ,
            self.UPDATE,
            self.DELETE,
            self.RESTORE,
        }

    def is_security_event(self) -> bool:
        """Check if this is a security-related event.

        Returns:
            bool: True if this is a security event, False otherwise
        """
        return self in {
            self.ADMIN_LOGIN_SUCCESS,
            self.ADMIN_LOGIN_FAILED,
            self.LOGIN,
            self.LOGIN_FAILED,
            self.AUTH_FAILURE,
            self.SESSION_REVOKED,
            self.PASSWORD_RESET_REQUESTED,
            self.PASSWORD_RESET_COMPLETED,
        }

    def get_category(self) -> str:
        """Get the category of this audit action.

        Returns:
            str: The category name (e.g., 'authentication', 'user_management')
        """
        if self.is_security_event():
            return "authentication"
        if self.is_crud_operation():
            return "data_operation"
        if self.name.startswith("NOTIFICATION"):
            return "notification"
        if self.name.startswith("INVITE"):
            return "invitation"
        if self.name.startswith("ADMIN"):
            return "admin_management"
        return "system"

    PASSWORD_RESET_FAILED = "password_reset_failed"
    PASSWORD_RESET_INITIATED = "password_reset_initiated"

    @classmethod
    def default(cls) -> "AuditActionEnum":
        return cls.USER_STATUS_CHANGE


class AuditSeverityEnum(BaseEnum):
    """Severity levels for audit events."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

    @classmethod
    def default(cls) -> "AuditSeverityEnum":
        return cls.INFO
