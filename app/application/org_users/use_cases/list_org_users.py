from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.org_users.dto.request.filters import OrgUserFilters
from app.application.org_users.dto.request.list import ListOrgUserDTO
from app.application.org_users.dto.response.org_user_list_response import (
    OrgUserListResponseDTO,
    PaginationMetadata,
)
from app.application.org_users.dto.response.org_user_response import OrgUserResponseDTO
from app.application.org_users.mappers import map_entity_to_response
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class ListOrgUsers:
    """
    Use case for retrieving a paginated list of organization users.
    """

    def __init__(
        self,
        repository: OrgUserRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, dto: ListOrgUserDTO) -> OrgUserListResponseDTO:
        with tracer.start_as_current_span("org_users.list") as span:
            span.set_attribute("organization_id", dto.organization_id)
            span.set_attribute("limit", dto.page_size)
            span.set_attribute("page", dto.page)
            if dto.search:
                span.set_attribute("search", dto.search)

            self._logger.info(
                "Listing org users",
                extra={
                    "organization_id": dto.organization_id,
                    "page": dto.page,
                    "limit": dto.page_size,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            # ---------------------------------------------------------
            # 🧾 Build searchable DB field filters
            # ---------------------------------------------------------
            filters = OrgUserFilters(
                id=None,
                name=None,
                email=None,
                username=None,
                role=dto.role.value if dto.role else None,
                permissions=dto.permissions,
                status=dto.status.value if dto.status else None,
                is_active=dto.is_active
                if dto.is_active is not None
                else (None if dto.include_inactive else True),
                organization_id=dto.organization_id,
                search=dto.search,
                created_after=dto.created_after,
                include_inactive=dto.include_inactive,
            )

            try:
                # ---------------------------------------------------------
                # 📥 Querying Repository
                # ---------------------------------------------------------
                async with self._unit_of_work:
                    users, total = await self._repository.get_org_users_paginated(
                        organization_id=filters.organization_id,
                        page=dto.page,
                        page_size=dto.page_size,
                        search=filters.search,
                        filters=filters,
                        sort_by=dto.sort_by.value if dto.sort_by else None,
                        sort_order=dto.sort_order.value if dto.sort_order else None,
                    )

                span.set_attribute("result_count", len(users))
                span.set_attribute("total_count", total)
                span.set_status(trace.Status(trace.StatusCode.OK))

                self._logger.info(
                    f"Retrieved {len(users)} users (Total: {total})",
                    extra={
                        "count": len(users),
                        "total": total,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(f"Failed to list org users: {str(e)}")
                raise

        # ---------------------------------------------------------
        # 📊 Pagination calculation
        # ---------------------------------------------------------
        total_pages = (total + dto.page_size - 1) // dto.page_size

        return OrgUserListResponseDTO(
            items=[
                OrgUserResponseDTO.model_validate(
                    map_entity_to_response(user), from_attributes=True
                )
                for user in users
            ],
            meta=PaginationMetadata(
                total=total,
                page=dto.page,
                page_size=dto.page_size,
                total_pages=total_pages,
                has_next=dto.page < total_pages,
                has_previous=dto.page > 1,
            ),
        )
