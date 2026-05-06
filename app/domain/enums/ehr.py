"""Electronic Health Record (EHR) Enumerations

This module defines enums related to Electronic Health Record systems, including:
- EHRIntegrationStatusEnum: Status of EHR system connectivity
- EHRSyncStatusEnum: Status of data synchronization jobs

When to use:
- When managing EHR system integrations
- For monitoring EHR data synchronization status
- When handling EHR-related workflows and processes
- For tracking the state of EHR connections and sync operations

Example:
    from app.domain.enums.ehr import (
        EHRIntegrationStatusEnum,
        EHRSyncStatusEnum
    )

    # Check EHR connection status
    if ehr_connection.status == EHRIntegrationStatusEnum.CONNECTED:
        # Proceed with EHR operations
        pass

    # Monitor sync status
    if sync_job.status == EHRSyncStatusEnum.RUNNING:
        # Show sync in progress
        pass
"""
from __future__ import annotations

from typing import TypeVar

from .base import BaseEnum

T = TypeVar('T', bound=BaseEnum)


class EHRIntegrationStatusEnum(BaseEnum):
    """Represents the possible status values for an EHR system integration.

    This enum tracks the connection state between the application and an
    external Electronic Health Record system.

    Values:
        INACTIVE: Integration is not active or has been disabled.
                 No connection attempts will be made in this state.

        PENDING: Integration is being set up or is in the process of
                 establishing a connection. This is a transitional state.

        CONNECTED: Successfully connected to the EHR system.
                   Data can be exchanged between systems.

        DISCONNECTED: Connection to the EHR system has been lost.
                      The system will attempt to reconnect automatically.

        ERROR: An error occurred during connection or communication.
               Manual intervention may be required to resolve the issue.
    """

    INACTIVE = "inactive"
    PENDING = "pending"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"

    @classmethod
    def default(cls) -> "EHRIntegrationStatusEnum":
        """Get the default integration status.

        Returns:
            EHRIntegrationStatusEnum: The default status (INACTIVE)
        """
        return cls.INACTIVE

    @classmethod
    def from_string(cls, value: str) -> "EHRIntegrationStatusEnum":
        """Safely convert a string to an EHRIntegrationStatusEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            EHRIntegrationStatusEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any EHRIntegrationStatusEnum

        Example:
            status = EHRIntegrationStatusEnum.from_string("connected")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid EHRIntegrationStatusEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_connected(self) -> bool:
        """Check if the integration is currently connected.

        Returns:
            bool: True if status is CONNECTED, False otherwise
        """
        return self == EHRIntegrationStatusEnum.CONNECTED

    def is_error_state(self) -> bool:
        """Check if the integration is in an error or disconnected state.

        Returns:
            bool: True if status is ERROR or DISCONNECTED, False otherwise
        """
        return self in {
            EHRIntegrationStatusEnum.ERROR,
            EHRIntegrationStatusEnum.DISCONNECTED
        }

    def can_retry(self) -> bool:
        """Check if the integration can be retried in its current state.

        Returns:
            bool: True if a retry is possible, False otherwise
        """
        return self in {
            EHRIntegrationStatusEnum.DISCONNECTED,
            EHRIntegrationStatusEnum.ERROR,
            EHRIntegrationStatusEnum.PENDING
        }


class EHRSyncStatusEnum(BaseEnum):
    """Represents the possible status values for EHR data synchronization jobs.

    This enum tracks the state of background processes that synchronize data
    between the application and an external EHR system.

    Values:
        IDLE: No synchronization is currently in progress.
              This is the default state when no sync has been requested.

        RUNNING: A synchronization job is currently in progress.
                 This is a transitional state that indicates active processing.

        SUCCESS: The last synchronization completed successfully.
                 All data was transferred without errors.

        FAILED: The last synchronization attempt failed.
                Some or all data may not have been synchronized.
    """

    IDLE = "idle"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"

    @classmethod
    def default(cls) -> "EHRSyncStatusEnum":
        """Get the default sync status.

        Returns:
            EHRSyncStatusEnum: The default status (IDLE)
        """
        return cls.IDLE

    @classmethod
    def from_string(cls, value: str) -> "EHRSyncStatusEnum":
        """Safely convert a string to an EHRSyncStatusEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            EHRSyncStatusEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any EHRSyncStatusEnum

        Example:
            status = EHRSyncStatusEnum.from_string("running")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid EHRSyncStatusEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_active(self) -> bool:
        """Check if a sync is currently active.

        Returns:
            bool: True if status is RUNNING, False otherwise
        """
        return self == EHRSyncStatusEnum.RUNNING

    def is_completed(self) -> bool:
        """Check if the sync has completed (successfully or not).

        Returns:
            bool: True if status is SUCCESS or FAILED, False otherwise
        """
        return self in {
            EHRSyncStatusEnum.SUCCESS,
            EHRSyncStatusEnum.FAILED
        }

    def was_successful(self) -> bool:
        """Check if the last sync was successful.

        Returns:
            bool: True if status is SUCCESS, False otherwise
        """
        return self == EHRSyncStatusEnum.SUCCESS
