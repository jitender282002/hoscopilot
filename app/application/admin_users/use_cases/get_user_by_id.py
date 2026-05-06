from __future__ import annotations

from typing import Optional

import opentelemetry.trace as trace

from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class GetAdminByIdUseCase:
    """
    Elite use case: Get admin_users by ID
    - Returns domain entity internally
    - Converts to DTO only at the boundary (router)
    - Pure, testable, correct
    """

    def __init__(
        self,
        repository: AdminUserRepository,
        unit_of_work: UnitOfWork,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work

    async def execute(self, admin_id: int) -> Optional[AdminUser]:
        """
        Returns domain AdminUser or None if not found / soft-deleted / inactive
        """
        with tracer.start_as_current_span("get.user.by.id") as span:
            # Add span attributes here
            # span.set_attribute("key", value)
            async with self._unit_of_work as uow:
                admin = await self._repository.get_by_id(admin_id)
                return admin
