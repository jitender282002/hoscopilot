from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.interfaces import AdminUserRepository

if TYPE_CHECKING:
    from app.application.admin_users.dto.response.admin import AdminResponseDTO
import opentelemetry.trace as trace

tracer = trace.get_tracer(__name__)


class SearchUsers:
    """
    Use case for searching admin users with various filters.

    Handles:
    - Full-text search across name, email, and username
    - Role-based filtering
    - Status filtering (active/inactive)
    - Date range filtering
    - Pagination
    - Sorting
    """

    def __init__(self, repository: AdminUserRepository) -> None:
        self.repository = repository

    async def execute(
        self,
        current_admin: AdminUser,
        query: Optional[str] = None,
        role: Optional[str] = None,
        is_active: str | None = None,
        created_after: Optional[datetime] = None,
        created_before: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> dict:
        """
        Search for admin users based on various criteria.

        Args:
            current_admin: The admin performing the search
            query: Search term to match against name, email, or username
            role: Filter by role
            is_active: Filter by active status
            created_after: Filter users created after this date
            created_before: Filter users created before this date
            page: Page number (1-based)
            page_size: Number of items per page
            sort_by: Field to sort by (e.g., 'name', 'email', 'created_at')
            sort_order: Sort order ('asc' or 'desc')

        Returns:
            dict: Paginated list of matching admin users

        Raises:
            ValueError: If invalid parameters are provided
        """
        # 1. Validate inputs
        if page < 1:
            raise ValueError("Page must be 1 or greater")

        if page_size < 1 or page_size > 100:
            raise ValueError("Page size must be between 1 and 100")

        if sort_order.lower() not in ("asc", "desc"):
            raise ValueError("Sort order must be 'asc' or 'desc'")

        # 2. Build filters
        filters = {}
        if role is not None:
            filters["role"] = role
        if is_active is not None:
            filters["is_active"] = is_active

        # 3. Perform search
        users, total = await self.repository.search(
            query=query,
            filters=filters,
            created_after=created_after,
            created_before=created_before,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
        )

        # 4. Convert to DTOs
        user_dtos = [
            AdminResponseDTO(
                id=user.id,
                name=user.name,
                email=str(user.email),
                username=str(user.username),
                role=user.role,
                is_active=user.is_active,
                created_at=user.created_at,
                updated_at=user.updated_at,
                last_login_at=user.last_login_at,
            )
            for user in users
        ]

        # 5. Return paginated response
        return {
            "items": user_dtos,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,  # ceiling division
        }
