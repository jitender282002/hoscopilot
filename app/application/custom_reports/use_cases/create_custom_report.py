"""Use case for creating a custom report."""

from typing import Any

from loguru import logger

from app.application.custom_reports.dto.request import CreateCustomReportDTO
from app.application.custom_reports.dto.response import CustomReportResponseDTO
from app.application.custom_reports.constants import AVAILABLE_COLUMNS, X_AXIS_COLUMNS, Y_AXIS_COLUMNS
from app.domain.custom_reports.entities import CustomReport
from app.domain.custom_reports.interfaces import CustomReportRepositoryInterface
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class CreateCustomReportUseCase:
    """Use case for creating a custom report."""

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
        self, dto: CreateCustomReportDTO, user_id: int, organization_id: int
    ) -> CustomReportResponseDTO:
        """
        Create a new custom report.

        Args:
            dto: CreateCustomReportDTO with report configuration
            user_id: ID of the user creating the report
            organization_id: Organization ID

        Returns:
            CustomReportResponseDTO with created report details
        """
        try:
            # Validate output_filters - must be valid column names
            invalid_columns = [col for col in dto.output_filters if col not in AVAILABLE_COLUMNS]
            if invalid_columns:
                raise ValueError(
                    f"Invalid column names in output_filters: {invalid_columns}. "
                    f"Valid columns are: {AVAILABLE_COLUMNS}"
                )

            # Validate x_axis - must be a valid column (preferably from X_AXIS_COLUMNS)
            if dto.x_axis not in AVAILABLE_COLUMNS:
                raise ValueError(
                    f"Invalid x_axis column: {dto.x_axis}. "
                    f"Valid columns are: {AVAILABLE_COLUMNS}"
                )
            
            # Warn if x_axis is not a recommended column (but still allow it)
            if dto.x_axis not in X_AXIS_COLUMNS:
                self._logger.warning(
                    f"X-axis column '{dto.x_axis}' is not a recommended grouping column. "
                    f"Recommended columns: {X_AXIS_COLUMNS}"
                )

            # Validate y_axis - must be a valid column (preferably from Y_AXIS_COLUMNS)
            if dto.y_axis not in AVAILABLE_COLUMNS:
                raise ValueError(
                    f"Invalid y_axis column: {dto.y_axis}. "
                    f"Valid columns are: {AVAILABLE_COLUMNS}"
                )
            
            # Warn if y_axis is not a recommended column (but still allow it)
            if dto.y_axis not in Y_AXIS_COLUMNS:
                self._logger.warning(
                    f"Y-axis column '{dto.y_axis}' is not a recommended numeric column. "
                    f"Recommended columns: {Y_AXIS_COLUMNS}"
                )

            async with self._unit_of_work:
                # Create domain entity
                report = CustomReport(
                    report_name=dto.report_name,
                    output_filters=dto.output_filters,
                    x_axis=dto.x_axis,
                    y_axis=dto.y_axis,
                    organization_id=dto.organization_id or organization_id,
                    created_by=user_id,
                    configuration=dto.configuration,
                    is_active=True,
                )

                # Save to repository
                created_report = await self._repository.create(report)
                await self._unit_of_work.commit()

                self._logger.info(
                    f"Custom report created: {dto.report_name} (ID: {created_report.id})"
                )

                return CustomReportResponseDTO(
                    id=created_report.id,
                    report_name=created_report.report_name,
                    output_filters=created_report.output_filters,
                    x_axis=created_report.x_axis,
                    y_axis=created_report.y_axis,
                    organization_id=created_report.organization_id,
                    created_by=created_report.created_by,
                    configuration=created_report.configuration,
                    is_active=created_report.is_active,
                    send_email_daily=getattr(created_report, "send_email_daily", False),
                    created_at=created_report.created_at,
                    updated_at=created_report.updated_at,
                )

        except ValueError as e:
            self._logger.warning(f"Validation error creating custom report: {str(e)}")
            raise
        except Exception as e:
            self._logger.error(f"Error creating custom report: {str(e)}", exc_info=True)
            raise
