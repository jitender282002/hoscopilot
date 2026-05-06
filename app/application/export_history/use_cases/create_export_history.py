"""Create Export History Use Case."""
from __future__ import annotations

from datetime import datetime
from typing import Any

import opentelemetry.trace as trace

from app.application.export_history.dto.request import CreateExportHistoryDTO
from app.application.export_history.dto.response import CreateExportHistoryResponseDTO
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.export_history.entities import ExportHistory
from app.domain.export_history.interfaces import ExportHistoryRepositoryInterface

tracer = trace.get_tracer(__name__)


class CreateExportHistoryUseCase:
    """Use case for creating export history."""

    def __init__(
        self,
        export_history_repo: ExportHistoryRepositoryInterface,
        audit_logger: Any,
        validator: Any = None,
        unit_of_work: Any = None,
    ):
        self._repository = export_history_repo
        self.audit_logger = audit_logger
        self._validator = validator
        self.unit_of_work = unit_of_work

    async def execute(
        self, dto: CreateExportHistoryDTO
    ) -> CreateExportHistoryResponseDTO:
        with tracer.start_as_current_span("export_history.create") as span:
            span.set_attribute("user_id", dto.user_id)
            span.set_attribute("organization_id", dto.organization_id)

            try:
                # Create entity
                # Constructing filename pattern: name_timestamp.type
                timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
                filename = f"{dto.export_name}_{timestamp}.{dto.export_type.value}"

                entity = ExportHistory(
                    user_id=str(dto.user_id),
                    export_type=dto.export_type.value,
                    resource_type=dto.data_source,
                    filename=filename,
                    status="pending",
                    error_message=None,
                )

                # Persist
                created_entity = await self._repository.create(entity)

                # Log audit
                if self.unit_of_work:
                    from app.domain.export_history.events import event_export_created
                    event = event_export_created(created_entity, actor_id=int(dto.user_id) if dto.user_id.isdigit() else None)
                    self.unit_of_work.collect([event])
                    await self.unit_of_work.commit()
                elif self.audit_logger:
                    # Fallback
                    await self.audit_logger.log(
                        action=AuditActionEnum.CREATE,
                        target_type=AuditTargetTypeEnum.SYSTEM,
                        resource_id=str(created_entity.id),
                        details={
                            "export_name": dto.export_name,
                            "type": dto.export_type.value,
                            "user_id": dto.user_id,
                        },
                    )

                return CreateExportHistoryResponseDTO(
                    id=created_entity.id if created_entity.id is not None else 0,
                    status=created_entity.status,
                    message="Export initiated successfully",
                    created_at=created_entity.created_at or datetime.now(timezone.utc),
                )

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                raise
