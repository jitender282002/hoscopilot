"""Bulk Update System Settings Use Case."""

from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.system_settings.dto.response import (
    SystemSettingListResponseDTO,
    SystemSettingResponseDTO,
    BulkUpdateSystemSettingDTO,
)
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.domain.system_settings.interfaces import SystemSettingRepository

tracer = trace.get_tracer(__name__)


class BulkUpdateSettingsUseCase:
    """Use case for bulk updating multiple system settings."""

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
        self, dto: BulkUpdateSystemSettingDTO, updated_by: int
    ) -> SystemSettingListResponseDTO:
        """
        Update multiple system settings at once.

        Args:
            dto: Bulk update request DTO
            updated_by: ID of user making the updates

        Returns:
            SystemSettingListResponseDTO with updated settings

        Raises:
            BulkUpdateSystemSettingError: If any updates fail
        """
        with tracer.start_as_current_span("system_settings.bulk_update") as span:
            span.set_attribute("settings_count", len(dto.settings))
            span.set_attribute("updated_by", updated_by)

            self._logger.info(
                "Bulk updating system settings...",
                extra={
                    "count": len(dto.settings),
                    "updated_by": updated_by,
                    "trace_id": span.get_span_context().trace_id,
                },
            )

            try:
                # Assuming repository.bulk_update handles UOW or we need to wrap it.
                # Since bulk_update typically modifies multiple rows, we should control UOW here.
                # However, the previous implementation didn't show UOW usage (it might have been implicit in repo or missing).
                # We will wrap in UOW.

                async with self._unit_of_work as uow:
                    updated_settings = await self._repository.bulk_update(
                        dto.settings, updated_by
                    )

                    # Audit Log
                    from app.domain.system_settings.events import (
                        event_settings_bulk_updated,
                    )

                    event = event_settings_bulk_updated(
                        actor_id=str(updated_by),
                        count=len(updated_settings),
                        keys=list(dto.settings.keys()),
                    )
                    # Use uow.collect via the context manager variable 'uow' which is self._unit_of_work
                    uow.collect([event])
                    # Commit happens automatically on context exit

                    setting_dtos = [
                        SystemSettingResponseDTO.model_validate(setting.to_dict())
                        for setting in updated_settings
                    ]

                    self._logger.info(
                        "System settings bulk updated successfully",
                        extra={
                            "count": len(setting_dtos),
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    return SystemSettingListResponseDTO(
                        settings=setting_dtos,
                        total=len(setting_dtos),
                        page=1,
                        limit=len(setting_dtos),
                    )

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                # Get list of failed keys if possible
                failed_keys = (
                    list(dto.settings.keys()) if hasattr(e, "failed_keys") else []
                )
                from app.domain.system_settings.exceptions import (
                    BulkUpdateSystemSettingError,
                )

                if not isinstance(e, BulkUpdateSystemSettingError):
                    self._logger.error(f"Failed to bulk update settings: {str(e)}")
                    raise BulkUpdateSystemSettingError(failed_keys) from e
                raise
