from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.domain.organizations.entities import Organization
from app.domain.organizations.interfaces import OrganizationRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class GetOrganizationById:
    def __init__(
        self, repository: OrganizationRepository, unit_of_work: UnitOfWork, logger: Any
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, org_id: int) -> Organization:
        with tracer.start_as_current_span("organizations.get_by_id") as span:
            span.set_attribute("organization_id", org_id)

            async with self._unit_of_work as uow:
                org = await self._repository.get_by_id(org_id)
                if not org:
                    from app.domain.organizations.exceptions import (
                        OrganizationNotFoundError,
                    )

                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Organization not found")
                    )
                    raise OrganizationNotFoundError(organization_id=org_id)

                self._logger.info(
                    "Organization retrieved",
                    extra={
                        "org_id": org_id,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )
                span.set_status(trace.Status(trace.StatusCode.OK))
                return org
