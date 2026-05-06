"""Get System Setting Use Case."""

from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.system_settings.dto.response import SystemSettingResponseDTO
from app.domain.system_settings.interfaces import SystemSettingRepository

tracer = trace.get_tracer(__name__)


class GetSystemSettingUseCase:
    """Use case for getting a specific system setting."""

    def __init__(self, repository: SystemSettingRepository, logger: Any):
        self._repository = repository
        self._logger = logger

    async def execute(self, key: str) -> SystemSettingResponseDTO:
        """
        Get a specific system setting by key.

        Args:
            key: The setting key

        Returns:
            SystemSettingResponseDTO

        Raises:
            SystemSettingNotFoundError: If setting not found
        """
        with tracer.start_as_current_span("system_settings.get") as span:
            span.set_attribute("key", key)

            setting = await self._repository.get_by_key(key)
            if not setting:
                from app.domain.system_settings.exceptions import (
                    SystemSettingNotFoundError,
                )

                span.set_status(
                    trace.Status(trace.StatusCode.ERROR, "Setting not found")
                )
                raise SystemSettingNotFoundError(key)

            self._logger.info(
                "System setting retrieved",
                extra={"key": key, "trace_id": span.get_span_context().trace_id},
            )
            span.set_status(trace.Status(trace.StatusCode.OK))

            return SystemSettingResponseDTO.model_validate(setting.to_dict())
