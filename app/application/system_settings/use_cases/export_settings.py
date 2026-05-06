"""Export System Settings Use Case."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from typing import Optional

import opentelemetry.trace as trace

from app.application.system_settings.dto.response import ExportSystemSettingsResponseDTO
from app.domain.system_settings.entities import SettingCategory
from app.domain.system_settings.interfaces import SystemSettingRepository

tracer = trace.get_tracer(__name__)


class ExportSettingsUseCase:
    """Use case for exporting system settings."""

    def __init__(self, repository: SystemSettingRepository, logger: Any):
        self._repository = repository
        self._logger = logger

    async def execute(
        self,
        category: Optional[SettingCategory] = None,
        format: str = "json",
        include_private: bool = False,
    ) -> ExportSystemSettingsResponseDTO:
        """
        Export system settings in specified format.

        Args:
            category: Filter by category
            format: Export format (json, yaml)
            include_private: Include private settings

        Returns:
            ExportSystemSettingsResponseDTO
        """
        with tracer.start_as_current_span("system_settings.export") as span:
            span.set_attribute("format", format)
            if category:
                span.set_attribute("category", str(category))
            span.set_attribute("include_private", include_private)

            settings = await self._repository.export_settings(
                category=category, include_private=include_private
            )

            self._logger.info(
                "System settings exported",
                extra={
                    "format": format,
                    "count": len(settings) if hasattr(settings, "__len__") else 0,
                    "trace_id": span.get_span_context().trace_id,
                },
            )
            span.set_status(trace.Status(trace.StatusCode.OK))

            return ExportSystemSettingsResponseDTO(
                settings=settings, exported_at=datetime.now(timezone.utc), format=format
            )
