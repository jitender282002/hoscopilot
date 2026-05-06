from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.domain.org_users.entities import OrgUser
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class GetOrgUserById:
    def __init__(
        self, repository: OrgUserRepository, unit_of_work: UnitOfWork, logger: Any
    ):
        self.repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, user_id: int) -> OrgUser:
        with tracer.start_as_current_span("org_users.get_by_id") as span:
            span.set_attribute("user_id", user_id)

            try:
                async with self._unit_of_work as uow:
                    user = await self.repository.get_by_id(user_id)
                    if not user:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User not found")
                        )
                        self._logger.warning(f"Org user not found: {user_id}")
                        from app.domain.org_users.exceptions import OrgUserNotFoundError

                        raise OrgUserNotFoundError(user_id=user_id)

                    span.set_attribute("organization_id", user.organization_id)
                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        f"Retrieved org user: {user.id}",
                        extra={
                            "user_id": user.id,
                            "organization_id": user.organization_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    return user
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                if "not found" not in str(e).lower():
                    self._logger.error(f"Failed to get org user {user_id}: {str(e)}")
                raise
