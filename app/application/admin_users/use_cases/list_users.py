from __future__ import annotations

from typing import Any, Optional

from opentelemetry.trace.status import Status, StatusCode

from app.application.admin_users.dto.request.filters import AdminUserFilters
from app.application.admin_users.dto.request.list import ListAdminUserDTO
from app.application.admin_users.dto.response.admin import (
    AdminResponseDTO,
    AdminListResponseDTO,
    PaginationMetadata,
)
from app.domain.admin_users.entities import AdminUser


class ListAdminsUseCase:
    """
    Use case for retrieving a paginated list of admin users.
    """

    def __init__(
        self,
        repository: Any,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
        tracer: Optional[Any] = None,
        security_logger: Optional[Any] = None,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger
        self.tracer = tracer
        self.security_logger = security_logger
        self._logger = logger

    async def execute(
        self, dto: ListAdminUserDTO, *, current_user: Optional[AdminUser] = None
    ) -> AdminListResponseDTO:
        # Create a context manager that works with or without a tracer
        if self.tracer is not None:
            span_ctx = self.tracer.start_as_current_span("admin_users.list")
            span = span_ctx.__enter__()
            # Set span attributes if we have a tracer
            span.set_attributes(
                {
                    "admin.actor_id": str(current_user.id) if current_user else None,
                    "admin.filters.role": dto.role.value if dto.role else None,
                    "admin.filters.is_active": dto.is_active,
                    "admin.filters.include_inactive": dto.include_inactive,
                    "admin.pagination.page": dto.page,
                    "admin.pagination.page_size": dto.page_size,
                }
            )
        else:
            # Create a dummy context manager for when tracer is not available
            class DummySpan:
                def set_attributes(self, *args, **kwargs):
                    pass

                def set_status(self, *args, **kwargs):
                    pass

                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc_val, exc_tb):
                    pass

            span_ctx = DummySpan()
            span = span_ctx

        try:
            # Log the operation
            self.logger.info(
                "Starting admin users list operation",
                extra={
                    "actor_id": str(current_user.id) if current_user else None,
                    "filters": {
                        "role": dto.role.value if dto.role else None,
                        "is_active": dto.is_active,
                        "include_inactive": dto.include_inactive,
                    },
                    "pagination": {
                        "page": dto.page,
                        "page_size": dto.page_size,
                    },
                },
            )

            # Build filter criteria
            filters = AdminUserFilters(
                is_active=dto.is_active if not dto.include_inactive else None,
                role=dto.role,
                search=dto.search,
                email=dto.email,  # Pass email filter for partial match
                username=dto.username,  # Pass username filter for partial match
            )

            # Get paginated results
            async with self._unit_of_work as uow:
                items, total = await self._repository.get_admin_users_paginated(
                    page=dto.page,
                    page_size=dto.page_size,
                    search=dto.search,
                    filters=filters,
                    sort_by=None,
                    sort_order=None,
                )

            # Convert to DTOs
            admin_dtos = [AdminResponseDTO.model_validate(admin) for admin in items]

            # Log successful operation
            if self.security_logger and current_user:
                await self.security_logger.log_security_event(
                    event_type="admin_list_access",
                    severity="info",
                    details={
                        "user_id": str(current_user.id) if current_user else None,
                        "action": "list_admin_users",
                        "filters": {
                            "role": dto.role.value if dto.role else None,
                            "is_active": dto.is_active,
                            "include_inactive": dto.include_inactive,
                        },
                        "result_count": len(admin_dtos),
                    },
                )

            # Create response DTO
            return AdminListResponseDTO(
                items=admin_dtos,
                pagination=PaginationMetadata(
                    total=total,
                    total_pages=(total + dto.page_size - 1) // dto.page_size,
                    page=dto.page,
                    page_size=dto.page_size,
                    has_next=dto.page * dto.page_size < total,
                    has_previous=dto.page > 1,
                ),
            )

        except Exception as e:
            # Log the error
            self.logger.error(
                "Error listing admin users",
                exc_info=True,
                extra={
                    "error": str(e),
                    "actor_id": str(current_user.id) if current_user else None,
                },
            )

            # Set error status on span if available
            if hasattr(span, "set_status"):
                span.set_status(Status(StatusCode.ERROR, str(e)))

            # Re-raise the exception
            raise

        finally:
            # Clean up the span if we created one
            if self.tracer is not None and hasattr(span_ctx, "__exit__"):
                span_ctx.__exit__(None, None, None)
