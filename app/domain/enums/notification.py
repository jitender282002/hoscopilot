"""Notification Enumerations

This module defines enums related to the notification system, including:
- NotificationStatusEnum: Status of notification delivery
- NotificationTypeEnum: Types of notification channels
- NotificationEventTypeEnum: Types of notification-triggering events
- NotificationSeverityEnum: Severity levels for notifications
- NotificationTargetTypeEnum: Types of notification targets

When to use:
- When sending or processing notifications
- For configuring notification preferences
- When handling notification-related business logic
- For tracking notification delivery status

Example:
    from app.domain.enums.notification import (
        NotificationTypeEnum,
        NotificationStatusEnum,
        NotificationEventTypeEnum,
        NotificationSeverityEnum,
        NotificationTargetTypeEnum
    )

    # Create a notification
    notification = Notification(
        type=NotificationTypeEnum.EMAIL,
        status=NotificationStatusEnum.PENDING,
        event_type=NotificationEventTypeEnum.USER_INVITED,
        severity=NotificationSeverityEnum.INFO,
        target_type=NotificationTargetTypeEnum.USER
    )
"""
from __future__ import annotations

from typing import List, TypeVar

from .base import BaseEnum

T = TypeVar('T', bound=BaseEnum)


class NotificationStatusEnum(BaseEnum):
    """Represents the possible status values for a notification's lifecycle.

    This enum tracks the progress of a notification from creation through
    delivery and eventual consumption by the recipient.

    Values:
        PENDING: Notification is queued for sending but hasn't been processed yet.
                This is the initial state for all new notifications.

        SENT: Notification has been successfully sent to the delivery provider
              (email server, push notification service, etc.).

        DELIVERED: Notification has been confirmed as delivered to the
                   recipient's device or inbox.

        READ: Recipient has opened or viewed the notification.

        FAILED: There was an error sending the notification.
                Additional error details should be available in the notification's
                error field.
    """

    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"

    @classmethod
    def default(cls) -> "NotificationStatusEnum":
        """Get the default notification status.

        Returns:
            NotificationStatusEnum: The default status (PENDING)
        """
        return cls.PENDING

    @classmethod
    def from_string(cls, value: str) -> "NotificationStatusEnum":
        """Safely convert a string to a NotificationStatusEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            NotificationStatusEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any NotificationStatusEnum

        Example:
            status = NotificationStatusEnum.from_string("sent")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid NotificationStatusEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_terminal(self) -> bool:
        """Check if this status is a terminal state.

        Returns:
            bool: True if the status is READ or FAILED, False otherwise
        """
        return self in {self.READ, self.FAILED}

    def is_delivered(self) -> bool:
        """Check if the notification has been delivered or read.

        Returns:
            bool: True if status is DELIVERED or READ, False otherwise
        """
        return self in {self.DELIVERED, self.READ}


class NotificationTypeEnum(BaseEnum):
    """Represents the different channels through which notifications can be sent.

    Each notification type corresponds to a different delivery mechanism
    and may have different capabilities and limitations.

    Values:
        EMAIL: Standard email notification. Best for formal communications
               and when a persistent record is needed.

        PUSH: Mobile or desktop push notification. Ideal for time-sensitive
              alerts that require immediate attention.

        IN_APP: In-application notification. Displayed within the application's
                user interface. Best for non-critical updates and user engagement.

        SMS: Text message notification. Used for critical alerts when email or
             push notifications might not be reliable.
    """

    EMAIL = "email"
    PUSH = "push"
    IN_APP = "in_app"
    SMS = "sms"

    @classmethod
    def default(cls) -> "NotificationTypeEnum":
        """Get the default notification type.

        Returns:
            NotificationTypeEnum: The default type (EMAIL)
        """
        return cls.EMAIL

    @classmethod
    def from_string(cls, value: str) -> "NotificationTypeEnum":
        """Safely convert a string to a NotificationTypeEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            NotificationTypeEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any NotificationTypeEnum

        Example:
            notification_type = NotificationTypeEnum.from_string("push")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid NotificationTypeEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def supports_rich_content(self) -> bool:
        """Check if this notification type supports rich content (HTML, images, etc.).

        Returns:
            bool: True if the notification type supports rich content
        """
        return self in {self.EMAIL, self.IN_APP}

    def is_realtime(self) -> bool:
        """Check if this notification type is delivered in real-time.

        Returns:
            bool: True if the notification is delivered in real-time
        """
        return self in {self.PUSH, self.IN_APP}


class NotificationEventTypeEnum(BaseEnum):
    """Represents the types of events that can trigger notifications.

    Each event type corresponds to a specific business or system event
    that should result in a notification being sent to relevant parties.

    Values:
        USER_INVITED: Triggered when a new user is invited to join the platform
                     or an organization.

        PASSWORD_RESET: Triggered when a user requests a password reset.

        AUDIT_EVENT: Triggered for significant system events that are logged
                     in the audit trail and require notification.

        SYSTEM_ALERT: General system alerts and notifications.

        DATA_EXPORT_READY: Triggered when a requested data export is ready
                           for download.

        INTEGRATION_FAILURE: Triggered when an integration with an external
                             system fails or encounters an error.

        SECURITY_ALERT: Triggered for security-related events that require
                        immediate attention, such as multiple failed login
                        attempts or suspicious activity.
    """

    USER_INVITED = "user_invited"
    PASSWORD_RESET = "password_reset"
    AUDIT_EVENT = "audit_event"
    SYSTEM_ALERT = "system_alert"
    DATA_EXPORT_READY = "data_export_ready"
    INTEGRATION_FAILURE = "integration_failure"
    SECURITY_ALERT = "security_alert"

    @classmethod
    def default(cls) -> "NotificationEventTypeEnum":
        """Get the default event type.

        Returns:
            NotificationEventTypeEnum: The default type (AUDIT_EVENT)
        """
        return cls.AUDIT_EVENT

    @classmethod
    def from_string(cls, value: str) -> "NotificationEventTypeEnum":
        """Safely convert a string to a NotificationEventTypeEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            NotificationEventTypeEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any NotificationEventTypeEnum

        Example:
            event_type = NotificationEventTypeEnum.from_string("user_invited")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid NotificationEventTypeEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_security_related(self) -> bool:
        """Check if this event type is security-related.

        Returns:
            bool: True if the event is security-related
        """
        return self in {
            self.PASSWORD_RESET,
            self.SECURITY_ALERT,
            self.INTEGRATION_FAILURE
        }


class NotificationSeverityEnum(BaseEnum):
    """Represents the severity levels for notifications.

    Severity levels help prioritize notifications and determine how they are
    presented to users. They can also be used to configure notification
    delivery preferences.

    Values:
        INFO: Informational message that doesn't require immediate action.
              Example: "Your weekly report is ready."

        WARNING: Indicates a potential issue that may need attention.
                 Example: "Your storage is almost full (85% used)."

        ERROR: Indicates a problem that needs attention.
               Example: "Failed to sync with external service."

        CRITICAL: Indicates a critical issue requiring immediate action.
                  Example: "Suspicious login attempt detected."
    """

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

    @classmethod
    def default(cls) -> "NotificationSeverityEnum":
        """Get the default severity level.

        Returns:
            NotificationSeverityEnum: The default severity (INFO)
        """
        return cls.INFO

    @classmethod
    def from_string(cls, value: str) -> "NotificationSeverityEnum":
        """Safely convert a string to a NotificationSeverityEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            NotificationSeverityEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any NotificationSeverityEnum

        Example:
            severity = NotificationSeverityEnum.from_string("warning")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid NotificationSeverityEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    @classmethod
    def get_ordered_severities(cls) -> List["NotificationSeverityEnum"]:
        """Get all severity levels in order of increasing severity.

        Returns:
            List[NotificationSeverityEnum]: Severity levels from least to most severe

        Example:
            for severity in NotificationSeverityEnum.get_ordered_severities():
                print(f"{severity}: {severity.get_display_name()}")
        """
        return [cls.INFO, cls.WARNING, cls.ERROR, cls.CRITICAL]

    def is_at_least(self, minimum_severity: "NotificationSeverityEnum") -> bool:
        """Check if this severity is at least as severe as the given minimum.

        Args:
            minimum_severity: The minimum severity level to compare against

        Returns:
            bool: True if this severity is >= the minimum severity

        Example:
            if severity.is_at_least(NotificationSeverityEnum.ERROR):
                # Handle high severity notifications
                pass
        """
        ordered = self.get_ordered_severities()
        return ordered.index(self) >= ordered.index(minimum_severity)

    def get_display_name(self) -> str:
        """Get a human-readable display name for this severity.

        Returns:
            str: A formatted display name

        Example:
            print(severity.get_display_name())  # "Info" or "Critical"
        """
        return self.value.capitalize()


class NotificationTargetTypeEnum(BaseEnum):
    """Represents the types of entities that can be the target of a notification.

    This enum is used to categorize notifications based on what type of entity
    they are related to, which can be useful for routing and filtering.

    Values:
        USER: Notification is related to a specific user account.
              Example: "Your password was changed"

        ORGANIZATION: Notification is related to an organization.
                     Example: "New member joined your organization"

        SYSTEM: System-wide notification not tied to a specific user or org.
               Example: "Scheduled maintenance this weekend"

        INTEGRATION: Notification about an integration with an external system.
                    Example: "Integration with EHR system failed"

        AUDIT_LOG: Notification about an audit event.
                  Example: "Suspicious login attempt detected"
    """

    USER = "user"
    ORGANIZATION = "organization"
    SYSTEM = "system"
    INTEGRATION = "integration"
    AUDIT_LOG = "audit_log"

    @classmethod
    def default(cls) -> "NotificationTargetTypeEnum":
        """Get the default target type.

        Returns:
            NotificationTargetTypeEnum: The default target type (USER)
        """
        return cls.USER

    @classmethod
    def from_string(cls, value: str) -> "NotificationTargetTypeEnum":
        """Safely convert a string to a NotificationTargetTypeEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            NotificationTargetTypeEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any NotificationTargetTypeEnum

        Example:
            target_type = NotificationTargetTypeEnum.from_string("user")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid NotificationTargetTypeEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_user_facing(self) -> bool:
        """Check if this target type is typically user-facing.

        Returns:
            bool: True if the target type is typically shown to end users
        """
        return self in {self.USER, self.ORGANIZATION}
