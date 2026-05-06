from __future__ import annotations

import logging
from typing import List, Optional, Any

import opentelemetry.trace as trace

from app.application.admin_users.dto.request import CreateAdminDTO
from app.application.admin_users.dto.response.bulk_create_result import (
    BulkCreateResultDTO,
)
from app.application.admin_users.services.user_creation_service import (
    UserCreationService,
)
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums import AdminRoleEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class BulkCreateUsers:
    """
    Use case for bulk creating multiple admin users.

    Handles:
    - Permission validation
    - Batch creation of users
    - Email/username uniqueness validation
    - Transaction management
    - Partial success handling
    """

    def __init__(
        self,
        repository: AdminUserRepository,
        unit_of_work: UnitOfWork,
        password_service: Any,
        logger: logging.Logger,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._creation_service = UserCreationService(repository, password_service)
        self._logger = logger

    async def execute(
        self,
        user_dtos: List[CreateAdminDTO],
        current_admin: Optional[AdminUser] = None,
        send_welcome_email: bool = False,
    ) -> BulkCreateResultDTO:
        """Create multiple admin users in a single operation."""
        with tracer.start_as_current_span("admin_users.bulk_create") as span:
            span.set_attributes(
                {
                    "user_count": len(user_dtos),
                    "requested_by": current_admin.id if current_admin else None,
                }
            )

            if not user_dtos:
                return BulkCreateResultDTO(
                    success=False, created_count=0, failed_count=0, errors=[]
                )

            errors = []
            valid_users = []

            # Check permissions once at the start
            try:
                if current_admin and current_admin.role != AdminRoleEnum.SUPERADMIN:
                    raise PermissionError(
                        "Only superadmins can perform bulk user creation"
                    )
            except Exception as e:
                self._logger.error(f"Bulk create permission check failed: {e}", exc_info=True)
                return BulkCreateResultDTO(
                    success=False,
                    created_count=0,
                    failed_count=len(user_dtos),
                    errors=[
                        {
                            "index": i,
                            "email": dto.email,
                            "username": dto.username,
                            "error": str(e),
                        }
                        for i, dto in enumerate(user_dtos)
                    ],
                )

            # Process each user
            for i, dto in enumerate(user_dtos):
                user, error = await self._creation_service.validate_and_create_user(
                    dto,
                    created_by=current_admin,
                    skip_permission_check=True,  # Already checked permissions
                )

                if error:
                    errors.append(
                        {
                            "index": i,
                            "email": dto.email,
                            "username": dto.username,
                            **error,
                        }
                    )
                elif user:
                    valid_users.append(user)

            # Save all valid users in a single transaction
            created_users = []
            if valid_users:
                async with self._unit_of_work as uow:
                    created_users = await self._repository.create_bulk(valid_users)

                    # Collect events for all created users
                    from app.domain.admin_users.events import event_user_created

                    events = [
                        event_user_created(
                            user, current_admin.id if current_admin else 0
                        )
                        for user in created_users
                    ]
                    uow.collect(events)
                    # Commit happens automatically on context exit

                self._logger.info(
                    f"Created {len(created_users)} users, send_welcome_email={send_welcome_email}",
                    extra={
                        "created_count": len(created_users),
                        "failed_count": len(errors),
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

            return BulkCreateResultDTO(
                success=len(errors)
                < len(user_dtos),  # Success if at least one user was created
                created_users=created_users,
                created_count=len(created_users),
                failed_count=len(errors),
                errors=errors,
            )
