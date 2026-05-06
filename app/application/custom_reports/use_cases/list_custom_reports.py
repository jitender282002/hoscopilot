"""Use case for listing custom reports."""

from typing import Any, Optional

from loguru import logger

from app.application.custom_reports.dto.response import (
    CustomReportListResponseDTO,
    CustomReportResponseDTO,
)
from app.domain.custom_reports.interfaces import CustomReportRepositoryInterface
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class ListCustomReportsUseCase:
    """Use case for listing custom reports."""

    def __init__(
        self,
        repository: CustomReportRepositoryInterface,
        unit_of_work: UnitOfWork,
        logger_instance: Any = None,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        # Always use loguru logger for consistent logging
        self._logger = logger

    async def execute(
        self,
        organization_id: Optional[int] = None,
        user_id: Optional[int] = None,
        include_inactive: bool = False,
    ) -> CustomReportListResponseDTO:
        """
        List custom reports.

        Args:
            organization_id: Optional organization ID to filter by
            user_id: Optional user ID to filter by creator
            include_inactive: Whether to include inactive reports

        Returns:
            CustomReportListResponseDTO with list of reports
        """
        try:
            async with self._unit_of_work:
                # Get reports based on filters
                if organization_id:
                    reports = await self._repository.find_by_organization(
                        organization_id=organization_id,
                        include_inactive=include_inactive,
                    )
                elif user_id:
                    reports = await self._repository.find_by_creator(
                        user_id=user_id,
                        include_inactive=include_inactive,
                    )
                else:
                    # Get all reports (for admin)
                    reports = await self._repository.find_by_organization(
                        organization_id=None,
                        include_inactive=include_inactive,
                    )

                # Convert to response DTOs
                report_dtos = [
                    CustomReportResponseDTO(
                        id=report.id,
                        report_name=report.report_name,
                        output_filters=report.output_filters,
                        x_axis=report.x_axis,
                        y_axis=report.y_axis,
                        organization_id=report.organization_id,
                        created_by=report.created_by,
                        configuration=report.configuration,
                        is_active=report.is_active,
                        send_email_daily=getattr(report, "send_email_daily", False),
                        created_at=report.created_at,
                        updated_at=report.updated_at,
                    )
                    for report in reports
                ]

                self._logger.info(f"Listed {len(report_dtos)} custom reports")

                return CustomReportListResponseDTO(
                    reports=report_dtos,
                    total=len(report_dtos),
                )

        except Exception as e:
            self._logger.error(f"Error listing custom reports: {str(e)}", exc_info=True)
            raise
