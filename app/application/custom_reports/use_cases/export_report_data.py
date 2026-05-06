"""Use case for exporting custom report data to CSV and Excel."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from loguru import logger

from app.application.custom_reports.dto.request import GenerateReportDataDTO, AdHocGenerateReportDataDTO
from app.application.custom_reports.constants import CHARGE_ANALYSIS_COLUMNS
from app.domain.custom_reports.interfaces import CustomReportRepositoryInterface
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.application.custom_reports.use_cases.generate_report_data import GenerateReportDataUseCase
from app.domain.admin_users.services.email_service import EmailMessage, EmailAttachment


class ExportReportDataUseCase:
    """Use case for exporting custom report data to CSV or Excel. Can send report by email when send_email is enabled."""

    def __init__(
        self,
        repository: CustomReportRepositoryInterface,
        unit_of_work: UnitOfWork,
        email_service: Optional[Any] = None,
        logger_instance: Any = None,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._email_service = email_service
        self._logger = logger
        self._logger_instance = logger_instance

    async def execute(
        self,
        dto: GenerateReportDataDTO | AdHocGenerateReportDataDTO,
        export_format: str = "csv",
        organization_id: Optional[int] = None,
    ) -> tuple[bytes, str, str]:
        """
        Export custom report data to specified format. Optionally send by email when dto.send_email is True and dto.email_to is set.
        """
        try:
            generate_use_case = GenerateReportDataUseCase(
                repository=self._repository,
                unit_of_work=self._unit_of_work,
            )
            if isinstance(dto, AdHocGenerateReportDataDTO):
                report_data = await generate_use_case.execute_adhoc(dto, organization_id)
            else:
                report_data = await generate_use_case.execute(dto, organization_id)
            if export_format.lower() == "xlsx":
                file_bytes, filename, content_type = await self._export_to_excel(report_data)
            else:
                file_bytes, filename, content_type = await self._export_to_csv(report_data)
            # Send report by email when enabled (custom report email delivery)
            send_email = getattr(dto, "send_email", False)
            email_to = getattr(dto, "email_to", None) or []
            if send_email and email_to and self._email_service:
                await self._send_report_email(
                    to_addresses=email_to,
                    report_name=report_data.report_name,
                    file_bytes=file_bytes,
                    filename=filename,
                    content_type=content_type,
                )
            return file_bytes, filename, content_type
        except Exception as e:
            self._logger.error(f"Error exporting report data: {str(e)}", exc_info=True)
            raise

    async def _send_report_email(
        self,
        to_addresses: List[str],
        report_name: str,
        file_bytes: bytes,
        filename: str,
        content_type: str,
    ) -> None:
        """Send the exported report as an email attachment."""
        try:
            message = EmailMessage(
                to_addresses=to_addresses,
                subject=f"Custom Report: {report_name}",
                text_body=f"Please find the custom report '{report_name}' attached. Report scheduled per your preferences (11:00 AM CST).",
                attachments=[
                    EmailAttachment(filename=filename, content_type=content_type, content=file_bytes),
                ],
            )
            response = await self._email_service.send_email(message)
            if response.success:
                self._logger.info(f"Report email sent to {to_addresses} for '{report_name}'")
            else:
                self._logger.warning(f"Report email failed: {response.error_message}")
        except Exception as e:
            self._logger.warning(f"Could not send report email: {e}", exc_info=True)

    async def _export_to_csv(self, report_data) -> tuple[bytes, str, str]:
        """Export report data to CSV format."""
        output = io.StringIO()
        writer = csv.writer(output)

        # Write header row with display labels
        headers = [report_data.column_labels.get(col, col) for col in report_data.columns]
        writer.writerow(headers)

        # Write data rows
        for row in report_data.rows:
            row_values = [row.get(col, "") for col in report_data.columns]
            writer.writerow(row_values)

        # Generate filename
        safe_name = "".join(c if c.isalnum() or c in "-_ " else "_" for c in report_data.report_name)
        filename = f"{safe_name}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
        
        content = output.getvalue().encode("utf-8")
        return content, filename, "text/csv"

    async def _export_to_excel(self, report_data) -> tuple[bytes, str, str]:
        """Export report data to Excel format."""
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
            from openpyxl.utils import get_column_letter
        except ImportError:
            self._logger.warning("openpyxl not available, falling back to CSV")
            return await self._export_to_csv(report_data)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Report Data"

        # Define styles
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        # Write header row with display labels
        headers = [report_data.column_labels.get(col, col) for col in report_data.columns]
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        # Write data rows
        for row_idx, row in enumerate(report_data.rows, 2):
            for col_idx, col_name in enumerate(report_data.columns, 1):
                value = row.get(col_name, "")
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.border = thin_border
                
                # Format numeric columns
                col_info = CHARGE_ANALYSIS_COLUMNS.get(col_name, {})
                if col_info.get("data_type") == "numeric" and isinstance(value, (int, float)):
                    cell.number_format = "#,##0.00"

        # Auto-adjust column widths
        for col_idx, col_name in enumerate(report_data.columns, 1):
            max_length = len(report_data.column_labels.get(col_name, col_name))
            
            # Check data rows for max width
            for row in report_data.rows[:100]:  # Check first 100 rows
                value = row.get(col_name, "")
                if value is not None:
                    max_length = max(max_length, len(str(value)))
            
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[get_column_letter(col_idx)].width = adjusted_width

        # Freeze header row
        ws.freeze_panes = "A2"

        # Add metadata sheet
        ws_meta = wb.create_sheet("Report Info")
        ws_meta.append(["Report Name", report_data.report_name])
        ws_meta.append(["Generated At", report_data.generated_at.strftime("%Y-%m-%d %H:%M:%S")])
        ws_meta.append(["Total Records", report_data.total_records])
        ws_meta.append(["Total Available", report_data.total_available])
        
        if report_data.filters_applied:
            ws_meta.append([])
            ws_meta.append(["Filters Applied:"])
            if report_data.filters_applied.get("start_date"):
                ws_meta.append(["  Start Date", report_data.filters_applied["start_date"]])
            if report_data.filters_applied.get("end_date"):
                ws_meta.append(["  End Date", report_data.filters_applied["end_date"]])
            if report_data.filters_applied.get("additional_filters"):
                for key, value in report_data.filters_applied["additional_filters"].items():
                    ws_meta.append([f"  {key}", str(value)])

        # Style metadata sheet
        for cell in ws_meta["A"]:
            cell.font = Font(bold=True)
        for column in ws_meta.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if cell.value and len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            ws_meta.column_dimensions[column_letter].width = min(max_length + 2, 50)

        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        # Generate filename
        safe_name = "".join(c if c.isalnum() or c in "-_ " else "_" for c in report_data.report_name)
        filename = f"{safe_name}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        return output.getvalue(), filename, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
