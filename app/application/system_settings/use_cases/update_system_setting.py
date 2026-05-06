"""Update System Setting Use Case."""

from __future__ import annotations

from typing import Any, Optional

import opentelemetry.trace as trace

from app.application.system_settings.dto.response import (
    SystemSettingResponseDTO,
    UpdateSystemSettingDTO,
)
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.domain.system_settings.interfaces import SystemSettingRepository

tracer = trace.get_tracer(__name__)


class UpdateSystemSettingUseCase:
    """Use case for updating a system setting."""

    def __init__(
        self,
        repository: SystemSettingRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
        audit_logger: Any,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(
        self, key: str, dto: UpdateSystemSettingDTO, updated_by: Optional[int] = None
    ) -> SystemSettingResponseDTO:
        """
        Update a system setting value.

        Args:
            key: The setting key
            dto: Update request DTO
            updated_by: ID of user making the update

        Returns:
            SystemSettingResponseDTO

        Raises:
            SystemSettingNotFoundError: If setting not found
            SystemSettingNotEditableError: If setting is not editable
        """
        with tracer.start_as_current_span("system_settings.update") as span:
            span.set_attribute("key", key)
            if updated_by:
                span.set_attribute("updated_by", updated_by)

            self._logger.info(
                "Updating system setting...",
                extra={
                    "key": key,
                    "updated_by": updated_by,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                async with self._unit_of_work as uow:
                    setting = await self._repository.get_by_key(key)
                    if not setting:
                        from app.domain.system_settings.exceptions import (
                            SystemSettingNotFoundError,
                        )

                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "Setting not found")
                        )
                        raise SystemSettingNotFoundError(key)

                    if not setting.is_editable:
                        from app.domain.system_settings.exceptions import (
                            SystemSettingNotEditableError,
                        )

                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "Setting not editable")
                        )
                        raise SystemSettingNotEditableError(key)

                    old_value = setting.value

                    setting.update_value(dto.value, updated_by)
                    updated_setting = await self._repository.update(setting)

                    # Log audit event
                    # Audit log via domain event
                    from app.domain.system_settings.events import event_setting_updated

                    event = event_setting_updated(
                        key=key,
                        actor_id=str(updated_by) if updated_by else "system",
                        old_value=str(old_value),
                        new_value=str(updated_setting.value),
                    )
                    uow.collect([event])
                    # Commit happens automatically on context exit

                    self._logger.info(
                        "System setting updated successfully",
                        extra={
                            "key": key,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    return SystemSettingResponseDTO.model_validate(
                        updated_setting.to_dict()
                    )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                from app.domain.system_settings.exceptions import (
                    SystemSettingNotFoundError,
                    SystemSettingNotEditableError,
                )

                if not isinstance(
                    e, (SystemSettingNotFoundError, SystemSettingNotEditableError)
                ):
                    self._logger.error(f"Failed to update setting {key}: {str(e)}")
                raise
