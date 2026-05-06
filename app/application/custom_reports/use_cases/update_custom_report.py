"""Use case for updating a custom report (e.g. set send_email_daily for daily email)."""

from typing import Any

from loguru import logger

from app.application.custom_reports.dto.request import UpdateCustomReportDTO
from app.application.custom_reports.dto.response import CustomReportResponseDTO
from app.domain.custom_reports.entities import CustomReport
from app.domain.custom_reports.interfaces import CustomReportRepositoryInterface
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class UpdateCustomReportUseCase:
    """Update an existing custom report (name, filters, send_email_daily, etc.)."""

    def __init__(
        self,
        repository: CustomReportRepositoryInterface,
        unit_of_work: UnitOfWork,
        logger_instance: Any = None,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(
        self, report_id: int, dto: UpdateCustomReportDTO
    ) -> CustomReportResponseDTO:
        """Update a custom report. Only non-None fields in dto are applied."""
        async with self._unit_of_work:
            report = await self._repository.get_by_id(report_id)
            if not report:
                raise ValueError(f"Custom report with ID {report_id} not found")

            updates = {}
            if dto.report_name is not None:
                updates["report_name"] = dto.report_name
            if dto.output_filters is not None:
                updates["output_filters"] = dto.output_filters
            if dto.x_axis is not None:
                updates["x_axis"] = dto.x_axis
            if dto.y_axis is not None:
                updates["y_axis"] = dto.y_axis
            if dto.configuration is not None:
                updates["configuration"] = dto.configuration
            if dto.is_active is not None:
                updates["is_active"] = dto.is_active
            if dto.send_email_daily is not None:
                updates["send_email_daily"] = dto.send_email_daily

            updated_report = report.patch(**updates)
            saved = await self._repository.update(updated_report)
            await self._unit_of_work.commit()

            self._logger.info(
                f"Custom report updated: {report_id} (send_email_daily={saved.send_email_daily})"
            )

            return CustomReportResponseDTO(
                id=saved.id,
                report_name=saved.report_name,
                output_filters=saved.output_filters,
                x_axis=saved.x_axis,
                y_axis=saved.y_axis,
                organization_id=saved.organization_id,
                created_by=saved.created_by,
                configuration=saved.configuration,
                is_active=saved.is_active,
                send_email_daily=getattr(saved, "send_email_daily", False),
                created_at=saved.created_at,
                updated_at=saved.updated_at,
            )
