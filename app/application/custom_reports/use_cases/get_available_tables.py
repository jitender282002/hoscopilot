"""Use case for retrieving available columns for custom reports."""

from typing import Any

from loguru import logger

from app.application.custom_reports.constants import (
    CHARGE_ANALYSIS_COLUMNS,
    CHARGE_ANALYSIS_TABLE,
    X_AXIS_COLUMNS,
    Y_AXIS_COLUMNS,
    COLUMN_CATEGORIES,
)
from app.application.custom_reports.dto.response import (
    ColumnInfoDTO,
    AvailableColumnsResponseDTO,
)


class GetAvailableColumnsUseCase:
    """Use case for retrieving available columns from aprima_charge_analysis table."""

    def __init__(self, logger_instance: Any = None) -> None:
        # Always use loguru logger for consistent logging
        self._logger = logger

    async def execute(self) -> AvailableColumnsResponseDTO:
        """Get available columns for custom reports.
        
        Returns:
            AvailableColumnsResponseDTO with all column information
        """
        columns = []
        
        for column_name, column_info in CHARGE_ANALYSIS_COLUMNS.items():
            columns.append(
                ColumnInfoDTO(
                    column_name=column_name,
                    display_name=column_info["display_name"],
                    description=column_info.get("description"),
                    data_type=column_info["data_type"],
                    category=column_info["category"],
                )
            )
        
        self._logger.info(f"Retrieved {len(columns)} available columns for custom reports")
        
        return AvailableColumnsResponseDTO(
            table_name=CHARGE_ANALYSIS_TABLE,
            columns=columns,
            x_axis_columns=X_AXIS_COLUMNS,
            y_axis_columns=Y_AXIS_COLUMNS,
            categories=COLUMN_CATEGORIES,
        )


# Keep old name for backward compatibility
GetAvailableTablesUseCase = GetAvailableColumnsUseCase
