from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.org_users.dto.request.activate import ActivateOrgUserDTO
from app.application.org_users.dto.response.org_user_response import OrgUserResponseDTO
from app.application.org_users.mappers import map_entity_to_response
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class ActivateOrgUserUseCase:
    """
    Use case to activate an org user account.

    Domain-driven approach:
    ✓ authorization validation
    ✓ load entity → call domain mutation (activate())
    ✓ persist changes + domain events
    ✓ commit transaction
    ✓ return DTO
    """

    def __init__(
        self,
        repository: OrgUserRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
        audit_logger: Any,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._repository = repository
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, org_user_id: int | str, payload: ActivateOrgUserDTO, actor_id: int
    ) -> OrgUserResponseDTO:
        """Activate an org user account."""

        # Convert to int if it's a string (from URL path parameter)
        org_user_id = int(org_user_id)

        with tracer.start_as_current_span("org_users.activate") as span:
            span.set_attribute("user_id", org_user_id)
            span.set_attribute("actor_id", actor_id)

            self._logger.info(
                "Activating org user...",
                extra={
                    "user_id": org_user_id,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    user = await self._repository.get_by_id(org_user_id)
                    if not user:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User not found")
                        )
                        raise ValueError(f"Org user with ID {org_user_id} not found")

                    span.set_attribute("organization_id", user.organization_id)

                    # Validate actor - prevent self-activation
                    if actor_id == org_user_id:
                        raise ValueError("Users cannot activate their own accounts")

                    user, event = user.activate(actor_id)

                    await self._repository.save(user)

                    uow.collect([event])
                    # Commit happens automatically on context exit
                    await self._audit_logger.log_event(
                        event_type="org_user_activated",
                        user_id=str(actor_id),
                        details={
                            "action": AuditActionEnum.UPDATE,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(user.id),
                            "organization_id": user.organization_id,
                            "email": user.email.value,
                            "reason": payload.reason
                            if hasattr(payload, "reason")
                            else None,
                        },
                    )

                    await uow.commit()

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        "Org user activated successfully",
                        extra={
                            "user_id": org_user_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return OrgUserResponseDTO.model_validate(
                        map_entity_to_response(user), from_attributes=True
                    )

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(
                    f"Failed to activate org user {org_user_id}: {str(e)}"
                )
                raise
