"""List System Settings Use Case."""

from __future__ import annotations

from typing import Any
from typing import Optional

import opentelemetry.trace as trace

from app.application.system_settings.dto.response import (
    SystemSettingListResponseDTO,
    SystemSettingResponseDTO,
)
from app.domain.system_settings.entities import SettingCategory
from app.domain.system_settings.interfaces import SystemSettingRepository

tracer = trace.get_tracer(__name__)


class ListSystemSettingsUseCase:
    """Use case for listing system settings with pagination and filtering."""

    def __init__(self, repository: SystemSettingRepository, logger: Any):
        self._repository = repository
        self._logger = logger

    async def execute(
        self,
        page: int = 1,
        limit: int = 20,
        category: Optional[SettingCategory] = None,
        is_public: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> SystemSettingListResponseDTO:
        """
        List system settings with pagination and filtering.

        Args:
            page: Page number (default: 1)
            limit: Items per page (default: 20)
            category: Filter by category
            is_public: Filter by public visibility
            search: Search query for key or description

        Returns:
            SystemSettingListResponseDTO with settings and pagination info
        """
        with tracer.start_as_current_span("system_settings.list") as span:
            span.set_attribute("page", page)
            span.set_attribute("limit", limit)
            if category:
                span.set_attribute("category", str(category))
            if is_public is not None:
                span.set_attribute("is_public", is_public)

            settings, total = await self._repository.list_all(
                page=page,
                limit=limit,
                category=category,
                is_public=is_public,
                search=search,
            )

            setting_dtos = [
                SystemSettingResponseDTO.model_validate(setting.to_dict())
                for setting in settings
            ]

            self._logger.info(
                "System settings listed",
                extra={
                    "count": len(setting_dtos),
                    "total": total,
                    "category": str(category) if category else None,
                    "trace_id": span.get_span_context().trace_id,
                },
            )
            span.set_status(trace.Status(trace.StatusCode.OK))

            return SystemSettingListResponseDTO(
                settings=setting_dtos, total=total, page=page, limit=limit
            )
