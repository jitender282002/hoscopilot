"""Audit Log Service implementation."""
from typing import Any, Dict, Optional


class AuditLogService:
    """Service for handling audit log operations."""

    def __init__(
        self,
        create_audit_log,
        get_audit_log_by_id,
        search_audit_logs,
        redact_sensitive_data=None,
        logger=None,
    ):
        """Initialize the audit log service with required dependencies.

        Args:
            create_audit_log: Callable to create an audit log entry
            get_audit_log_by_id: Callable to retrieve an audit log by ID
            search_audit_logs: Callable to search audit logs
            redact_sensitive_data: Callable to redact sensitive data
            logger: Logger instance for audit logging
        """
        self._create_audit_log = create_audit_log
        self._get_audit_log_by_id = get_audit_log_by_id
        self._search_audit_logs = search_audit_logs
        self._redact_sensitive_data = redact_sensitive_data
        self._logger = logger

    async def create_log(
        self,
        action: str,
        target_type: str,
        target_id: str,
        actor_id: str,
        organization_id: Optional[str] = None,
        status: str = "success",
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Create a new audit log entry.

        Args:
            action: Action performed (e.g., 'create', 'update', 'delete')
            target_type: Type of the target entity (e.g., 'user', 'document')
            target_id: ID of the target entity
            actor_id: ID of the user performing the action
            organization_id: Optional organization ID
            status: Status of the action (default: 'success')
            ip_address: Optional IP address of the actor
            user_agent: Optional user agent string
            metadata: Optional additional metadata

        Returns:
            The created audit log entry
        """
        try:
            # Redact any sensitive data from metadata before logging
            safe_metadata = (
                self._redact_sensitive_data(metadata or {})
                if self._redact_sensitive_data
                else (metadata or {})
            )

            log_entry = {
                "action": action,
                "target_type": target_type,
                "target_id": target_id,
                "actor_id": actor_id,
                "organization_id": organization_id,
                "status": status,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "metadata": safe_metadata,
            }

            result = await self._create_audit_log(log_entry)
            self._logger.info(
                "Created audit log", extra={"audit_log_id": str(result.get("id"))}
            )
            return result

        except Exception:
            self._logger.error("Failed to create audit log", exc_info=True)
            raise

    async def get_log_by_id(self, log_id: str) -> Dict[str, Any]:
        """Retrieve an audit log by its ID.

        Args:
            log_id: The ID of the audit log to retrieve

        Returns:
            The requested audit log entry
        """
        try:
            return await self._get_audit_log_by_id(log_id)
        except Exception:
            self._logger.error(f"Failed to get audit log {log_id}", exc_info=True)
            raise

    async def search_logs(
        self,
        filters: Optional[Dict[str, Any]] = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "timestamp",
        sort_order: str = "desc",
    ) -> Dict[str, Any]:
        """Search audit logs with pagination and filtering.

        Args:
            filters: Optional filters to apply to the search
            page: Page number (1-based)
            page_size: Number of items per page
            sort_by: Field to sort by
            sort_order: Sort order ('asc' or 'desc')

        Returns:
            A dictionary containing the paginated results and metadata
        """
        try:
            # Apply any necessary redaction to filters
            safe_filters = (
                self._redact_sensitive_data(filters or {})
                if self._redact_sensitive_data
                else (filters or {})
            )

            return await self._search_audit_logs(
                filters=safe_filters,
                page=page,
                page_size=page_size,
                sort_by=sort_by,
                sort_order=sort_order,
            )
        except Exception:
            self._logger.error("Failed to search audit logs", exc_info=True)
            raise

    def redact_data(self, data: Any) -> Any:
        """Redact sensitive data from the given input.

        Args:
            data: The data to redact (dict, list, or primitive)

        Returns:
            The redacted data
        """
        if not self._redact_sensitive_data:
            return data
        return self._redact_sensitive_data(data)
