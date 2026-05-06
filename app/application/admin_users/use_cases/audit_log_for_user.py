from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.interfaces import AdminUserRepository

if TYPE_CHECKING:
    from app.presentation.v1.audit.logs.schemas import ActivityLogEntryDTO
import opentelemetry.trace as trace

tracer = trace.get_tracer(__name__)


class AuditLogForUser:
    """
    Use case for retrieving audit logs for a specific admin user.

    Handles:
    - Permission validation
    - Audit log retrieval
    - Pagination
    - Filtering by date range
    """

    def __init__(self, repository: AdminUserRepository) -> None:
        self.repository = repository

    async def execute(
        self,
        target_admin_id: int,
        current_admin: AdminUser,
        action_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict:
        """
        Retrieve audit logs for a specific admin user.

        Args:
            target_admin_id: ID of the admin to get logs for
            current_admin: Admin making the request (must be a superadmin or the same user)
            action_type: Optional filter by action type
            start_date: Optional start date for filtering logs
            end_date: Optional end date for filtering logs
            page: Page number for pagination (1-based)
            page_size: Number of items per page

        Returns:
            dict: Dictionary containing paginated audit log entries and metadata

        Raises:
            ValueError: If admin not found or invalid parameters
            PermissionError: If current admin is not authorized
        """
        # 1. Validate inputs
        if page < 1:
            raise ValueError("Page must be 1 or greater")

        if page_size < 1 or page_size > 100:
            raise ValueError("Page size must be between 1 and 100")

        # 2. Verify current admin has permission
        if (
            not current_admin.role.is_superadmin()
            and current_admin.id != target_admin_id
        ):
            raise PermissionError("You can only view your own audit logs")

        # 3. Verify target admin exists
        target_admin = await self.repository.get_by_id(target_admin_id)
        if not target_admin:
            raise ValueError("Admin not found")

        # 4. Get audit logs through repository
        logs, total = await self.repository.view_activity(
            admin_id=target_admin_id,
            action_type=action_type,
            start_date=start_date,
            end_date=end_date,
            page=page,
            page_size=page_size,
        )

        # 5. Convert to DTOs
        log_dtos = [ActivityLogEntryDTO.model_validate(log, from_attributes=True) for log in logs]

        # 6. Return paginated response
        return {
            "items": log_dtos,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,  # ceiling division
        }
