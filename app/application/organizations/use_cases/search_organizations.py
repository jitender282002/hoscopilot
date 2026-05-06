from __future__ import annotations

from typing import Any
from typing import List

import opentelemetry.trace as trace

from app.application.organizations.dto.request.filters import OrganizationFilters
from app.domain.organizations.entities import Organization
from app.domain.organizations.interfaces import OrganizationRepository
from app.infrastructure.db.unit_of_work import UnitOfWork

tracer = trace.get_tracer(__name__)


class SearchOrganizations:
    def __init__(
        self,
        repository: OrganizationRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(
        self,
        query: str,
        skip: int = 0,
        limit: int = 50,
        filters: OrganizationFilters | None = None,
    ) -> List[Organization]:
        with tracer.start_as_current_span("organizations.search") as span:
            span.set_attribute("query", query)
            span.set_attribute("skip", skip)
            span.set_attribute("limit", limit)

            self._logger.info(
                "Searching organizations...",
                extra={
                    "query": query,
                    "skip": skip,
                    "limit": limit,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            async with self._unit_of_work:
                # Search organizations with query and filters
                organizations = await self._repository.search(
                    query=query,
                    filters=filters or OrganizationFilters(),
                    skip=skip,
                    limit=limit,
                )

                self._logger.info(
                    "Organizations search completed",
                    extra={
                        "count": len(organizations),
                        "trace_id": span.get_span_context().trace_id,
                    },
                )
                span.set_status(trace.Status(trace.StatusCode.OK))
                return organizations
