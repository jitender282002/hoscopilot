from __future__ import annotations

from typing import Any, Tuple
from typing import List

import opentelemetry.trace as trace

from app.domain.organizations.entities import Organization
from app.domain.organizations.interfaces import OrganizationRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class ListOrganizations:
    def __init__(
        self, repository: OrganizationRepository, unit_of_work: UnitOfWork, logger: Any
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(
        self,
        skip: int = 0,
        limit: int = 100,
        include_deleted: bool = False,
        status: str | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        search: str | None = None,
    ) -> Tuple[List[Organization], int]:
        """List organizations with pagination.
        
        Returns:
            Tuple of (organizations list, total count)
        """
        with tracer.start_as_current_span("organizations.list") as span:
            span.set_attribute("skip", skip)
            span.set_attribute("limit", limit)
            if status:
                span.set_attribute("status", status)
            if search:
                span.set_attribute("search", search)

            async with self._unit_of_work:
                # Get organizations
                orgs = await self._repository.get_all(
                    skip=skip,
                    limit=limit,
                    include_inactive=True,
                    include_deleted=include_deleted,
                    status=status,
                    sort_by=sort_by,
                    sort_order=sort_order,
                    search=search,
                )
                
                # Get total count with same filters
                total = await self._repository.count_with_filters(
                    include_deleted=include_deleted,
                    status=status,
                    include_inactive=True,
                    search=search,
                )

                self._logger.info(
                    "Organizations listed",
                    extra={
                        "count": len(orgs),
                        "total": total,
                        "skip": skip,
                        "limit": limit,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )
                span.set_attribute("total_count", total)
                span.set_status(trace.Status(trace.StatusCode.OK))
                return orgs, total
