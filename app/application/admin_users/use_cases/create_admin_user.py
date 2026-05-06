from __future__ import annotations

from typing import Any, Optional

import opentelemetry.trace as trace

from app.application.admin_users.dto.request.create import CreateAdminDTO
from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.application.admin_users.services.user_creation_service import (
    UserCreationService,
)
from app.core.exceptions import BadRequestException
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.exceptions import (
    AdminPermissionDeniedError,
    AdminAlreadyExistsError,
    AdminPasswordPolicyError,
)
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums import AdminRoleEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class CreateAdminUserUseCase:
    def __init__(
        self,
        repository: AdminUserRepository,
        unit_of_work: UnitOfWork,
        password_service: Any,  # Argon2PasswordService
        logger: Any,
        audit_logger: Any,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._creation_service = UserCreationService(repository, password_service)
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, dto: CreateAdminDTO, *, created_by: Optional[AdminUser] = None
    ) -> AdminResponseDTO:
        """Create a new admin user."""
        with tracer.start_as_current_span("admin_users.create") as span:
            span.set_attributes(
                {
                    "email": str(dto.email),
                    "username": dto.username,
                    "role": dto.role.value
                    if hasattr(dto, "role")
                    else AdminRoleEnum.ADMIN.value,
                    "created_by": created_by.id if created_by else None,
                }
            )

            self._logger.info(
                "Admin creation requested",
                extra={
                    "email": dto.email,
                    "requested_by": getattr(created_by, "id", None),
                    "requested_by_role": getattr(created_by, "role", None),
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    # Use the shared service for validation and creation
                    (
                        admin,
                        error,
                    ) = await self._creation_service.validate_and_create_user(
                        dto, created_by
                    )

                    if error:
                        error_msg = error.get("error", "Failed to create user")
                        if (
                            "permission" in error_msg.lower()
                            or "authentication" in error_msg.lower()
                        ):
                            raise AdminPermissionDeniedError(reason=error_msg)
                        if "exists" in error_msg.lower():
                            raise AdminAlreadyExistsError(
                                email=dto.email, username=dto.username
                            )
                        if "password" in error_msg.lower():
                            raise AdminPasswordPolicyError(requirement=error_msg)
                        raise BadRequestException(error_msg)

                    # Save the user
                    admin = await self._repository.create(admin)

                    # Log audit event via domain event
                    from app.domain.admin_users.events import event_user_created

                    event = event_user_created(
                        user=admin, actor_id=created_by.id if created_by else 0
                    )
                    # 5. Collect events (commit happens automatically on context exit)
                    uow.collect([event])
                    span.set_attribute("admin.events_collected", True)

                    self._logger.info(
                        "Admin Created",
                        extra={
                            "admin_id": admin.id,
                            "email": admin.email.value,
                            "created_by": created_by.id if created_by else None,
                            "role": admin.role.value,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    return AdminResponseDTO.model_validate(admin, from_attributes=True)
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(f"Failed to create admin user: {str(e)}")
                raise

    # All user creation logic has been moved to UserCreationService
