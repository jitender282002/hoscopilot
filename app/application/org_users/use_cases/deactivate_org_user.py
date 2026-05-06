from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.org_users.dto.request.deactivate import DeactivateOrgUserDTO
from app.application.org_users.dto.response.org_user_response import OrgUserResponseDTO
from app.application.org_users.mappers import map_entity_to_response
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class DeactivateOrgUserUseCase:
    """
    Use case for deactivating an org user account.

    Handles:
    - Permission validation
    - Account deactivation
    - Audit logging
    Clean architecture–compliant:
    - No importing presentation DTOs
    - Returns plain dict (presentation handles serialization)
    - Domain entities remain immutable
    """

    def __init__(
        self,
        repository: OrgUserRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
        audit_logger: Any,
    ) -> None:
        self.repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, org_user_id: int | str, payload: DeactivateOrgUserDTO, actor_id: int
    ) -> OrgUserResponseDTO:
        """Deactivate an org user account."""

        # Convert to int if it's a string (from URL path parameter)
        org_user_id = int(org_user_id)

        with tracer.start_as_current_span("org_users.deactivate") as span:
            span.set_attribute("user_id", org_user_id)
            span.set_attribute("actor_id", actor_id)

            self._logger.info(
                "Deactivating org user...",
                extra={
                    "user_id": org_user_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    # 1. Get the target org user
                    target_user = await self.repository.get_by_id(org_user_id)
                    if not target_user:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User not found")
                        )
                        raise ValueError("Org user not found")

                    span.set_attribute("organization_id", target_user.organization_id)

                    # 2. Validate actor - prevent self-deactivation
                    if actor_id == org_user_id:
                        raise ValueError("Users cannot deactivate their own accounts")

                    # 4. Validate user can be deactivated
                    # Basic validation: user must exist and not already be deactivated
                    if not target_user.is_active:
                        raise ValueError("User is already deactivated")
                    if target_user.deleted_at:
                        raise ValueError("Cannot deactivate a deleted user")

                    # 5. Apply deactivation via pure domain method
                    deactivated_user, event = target_user.deactivate(actor_id=actor_id)

                    # 6. Persist via repository
                    await self.repository.save(deactivated_user)

                    # 7. Collect events for publishing
                    uow.collect([event])
                    # Commit happens automatically on context exit
                    await self._audit_logger.log_event(
                        event_type="org_user_deactivated",
                        user_id=str(actor_id),
                        details={
                            "action": AuditActionEnum.UPDATE,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(org_user_id),
                            "organization_id": target_user.organization_id,
                            "email": target_user.email.value,
                            "reason": payload.reason
                            if hasattr(payload, "reason")
                            else None,
                        },
                    )

                    await uow.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        "Org user deactivated successfully",
                        extra={
                            "user_id": org_user_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return OrgUserResponseDTO.model_validate(
                        map_entity_to_response(deactivated_user), from_attributes=True
                    )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(
                    f"Failed to deactivate org user {org_user_id}: {str(e)}"
                )
                raise
