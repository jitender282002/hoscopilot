"""Use case for exporting analytics data to Excel."""

from __future__ import annotations

import io
from datetime import date, datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from loguru import logger

from app.application.analytics.dto.request import AnalyticsOrganizationFilterDTO
from app.application.analytics.use_cases.get_ar_ageing import GetARAgeingUseCase
from app.application.analytics.use_cases.get_denial_analytics import GetDenialAnalyticsUseCase
from app.application.analytics.use_cases.get_financial_summarization import GetFinancialSummarizationUseCase
from app.application.analytics.use_cases.get_kpis import GetKPIsUseCase
from app.application.analytics.use_cases.get_provider_performance import GetProviderPerformanceUseCase
from app.application.analytics.use_cases.get_unbilled_claims_summary import GetUnbilledClaimsSummaryUseCase
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class AnalyticsType(str, Enum):
    """Analytics type for export."""

    KPIS = "kpis"
    FINANCIAL_SUMMARIZATION = "financial-summarization"
    PROVIDER_PERFORMANCE = "provider-performance"
    AR_AGEING = "ar-ageing"
    DENIAL_ANALYTICS = "denial-analytics"
    UNBILLED_CLAIMS_SUMMARY = "unbilled-claims-summary"
    ALL = "all"  # Export all analytics types in one file


class ExportAnalyticsUseCase:
    """Use case for exporting analytics data to Excel."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        get_kpis_use_case: GetKPIsUseCase,
        get_financial_summarization_use_case: GetFinancialSummarizationUseCase,
        get_provider_performance_use_case: GetProviderPerformanceUseCase,
        get_ar_ageing_use_case: GetARAgeingUseCase,
        get_denial_analytics_use_case: GetDenialAnalyticsUseCase,
        get_unbilled_claims_summary_use_case: GetUnbilledClaimsSummaryUseCase,
        logger_instance=None,
    ):
        self._unit_of_work = unit_of_work
        self._get_kpis_use_case = get_kpis_use_case
        self._get_financial_summarization_use_case = get_financial_summarization_use_case
        self._get_provider_performance_use_case = get_provider_performance_use_case
        self._get_ar_ageing_use_case = get_ar_ageing_use_case
        self._get_denial_analytics_use_case = get_denial_analytics_use_case
        self._get_unbilled_claims_summary_use_case = get_unbilled_claims_summary_use_case
        self._logger = logger_instance or logger

    async def execute(
        self, analytics_type: AnalyticsType, filters: AnalyticsOrganizationFilterDTO
    ) -> tuple[bytes, str]:
        """Export analytics data to Excel format.

        Args:
            analytics_type: Type of analytics to export, or 'all' to export all types
            filters: Organization and date filters

        Returns:
            Tuple of (excel_file_bytes, filename)
        """
        try:
            # If ALL is selected, export all types in one Excel file with multiple sheets
            if analytics_type == AnalyticsType.ALL:
                return await self._export_all_analytics(filters)
            
            # Get data based on analytics type
            if analytics_type == AnalyticsType.KPIS:
                data = await self._get_kpis_use_case.execute(filters)
                excel_bytes, filename = self._export_kpis_to_excel(data)
            elif analytics_type == AnalyticsType.FINANCIAL_SUMMARIZATION:
                data = await self._get_financial_summarization_use_case.execute(filters)
                excel_bytes, filename = self._export_financial_summarization_to_excel(data)
            elif analytics_type == AnalyticsType.PROVIDER_PERFORMANCE:
                data = await self._get_provider_performance_use_case.execute(filters)
                excel_bytes, filename = self._export_provider_performance_to_excel(data)
            elif analytics_type == AnalyticsType.AR_AGEING:
                data = await self._get_ar_ageing_use_case.execute(filters)
                excel_bytes, filename = self._export_ar_ageing_to_excel(data)
            elif analytics_type == AnalyticsType.DENIAL_ANALYTICS:
                data = await self._get_denial_analytics_use_case.execute(filters)
                excel_bytes, filename = self._export_denial_analytics_to_excel(data)
            elif analytics_type == AnalyticsType.UNBILLED_CLAIMS_SUMMARY:
                data = await self._get_unbilled_claims_summary_use_case.execute(filters)
                excel_bytes, filename = self._export_unbilled_claims_summary_to_excel(data)
            else:
                raise ValueError(f"Unknown analytics type: {analytics_type}")

            return excel_bytes, filename

        except Exception as e:
            self._logger.error(f"Error exporting analytics: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to export analytics: {str(e)}",
            )
    
    async def _export_all_analytics(self, filters: AnalyticsOrganizationFilterDTO) -> tuple[bytes, str]:
        """Export all analytics types in a single Excel file with multiple sheets."""
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="openpyxl is required for exporting all analytics. Please install it.",
            )

        wb = openpyxl.Workbook()
        wb.remove(wb.active)  # Remove default sheet

        # Export each analytics type as a separate sheet
        try:
            # 1. KPIs
            kpis_data = await self._get_kpis_use_case.execute(filters)
            ws_kpis = wb.create_sheet("KPIs")
            ws_kpis.append(["KPI Name", "Value", "Previous Value", "Change %", "Unit"])
            for kpi in kpis_data.kpis:
                ws_kpis.append([
                    kpi.name,
                    kpi.value,
                    kpi.previous_value or "",
                    f"{kpi.change_percentage}%" if kpi.change_percentage else "",
                    kpi.unit or "",
                ])
        except Exception as e:
            self._logger.warning(f"Error exporting KPIs: {str(e)}")
            ws_kpis = wb.create_sheet("KPIs")
            ws_kpis.append(["Error", f"Failed to load KPIs: {str(e)}"])

        try:
            # 2. Financial Summarization
            financial_data = await self._get_financial_summarization_use_case.execute(filters)
            ws_financial = wb.create_sheet("Financial Summarization")
            ws_financial.append(["Type", "Date", "Value", "Payer/Service Site"])
            
            # Charges Over Time
            for point in financial_data.charges:
                ws_financial.append(["Charges Over Time", point.date, point.value, ""])
            # Payments Over Time
            for point in financial_data.payments:
                ws_financial.append(["Payments Over Time", point.date, point.value, ""])
            # Adjustments Over Time
            for point in financial_data.adjustments:
                ws_financial.append(["Adjustments Over Time", point.date, point.value, ""])
            # Payments by Payer
            for point in financial_data.payments_by_payer:
                ws_financial.append(["Payments by Payer", "", point.value, point.payer])
            # Charges by Payer
            for point in financial_data.charges_by_payer:
                ws_financial.append(["Charges by Payer", "", point.value, point.payer])
        except Exception as e:
            self._logger.warning(f"Error exporting Financial Summarization: {str(e)}")
            ws_financial = wb.create_sheet("Financial Summarization")
            ws_financial.append(["Error", f"Failed to load Financial Summarization: {str(e)}"])

        try:
            # 3. Provider Performance
            provider_data = await self._get_provider_performance_use_case.execute(filters)
            ws_provider = wb.create_sheet("Provider Performance")
            ws_provider.append(["Provider", "Visits", "Revenue Per Visit", "GCR %"])
            
            # Combine data by provider
            providers = {}
            for point in provider_data.visits:
                providers[point.provider] = {"visits": point.value}
            for point in provider_data.revenue_per_visit:
                if point.provider not in providers:
                    providers[point.provider] = {}
                providers[point.provider]["revenue"] = point.value
            for point in provider_data.gcr_percentage:
                if point.provider not in providers:
                    providers[point.provider] = {}
                providers[point.provider]["gcr"] = point.value
            
            for provider, values in providers.items():
                ws_provider.append([
                    provider,
                    values.get("visits", ""),
                    values.get("revenue", ""),
                    values.get("gcr", ""),
                ])
        except Exception as e:
            self._logger.warning(f"Error exporting Provider Performance: {str(e)}")
            ws_provider = wb.create_sheet("Provider Performance")
            ws_provider.append(["Error", f"Failed to load Provider Performance: {str(e)}"])

        try:
            # 4. AR Ageing
            ar_data = await self._get_ar_ageing_use_case.execute(filters)
            ws_ar = wb.create_sheet("AR Ageing")
            ws_ar.append(["Range", "Insurance Amount", "Patient Amount"])
            for b in getattr(ar_data, "ageing_buckets", []) or []:
                ws_ar.append([b.range_label, b.insurance_amount, b.patient_amount])
        except Exception as e:
            self._logger.warning(f"Error exporting AR Ageing: {str(e)}")
            ws_ar = wb.create_sheet("AR Ageing")
            ws_ar.append(["Error", f"Failed to load AR Ageing: {str(e)}"])

        try:
            # 5. Denial Analytics
            denial_data = await self._get_denial_analytics_use_case.execute(filters)
            ws_denial = wb.create_sheet("Denial Analytics")
            ws_denial.append(["Date/Reason", "Denial Count", "Denial Amount", "Type"])
            
            # Denial Trend
            for point in denial_data.denial_trend:
                ws_denial.append([point.date, point.denial_count, point.denial_amount, "Trend"])
            # Denial Reasons
            for point in denial_data.denial_reasons:
                ws_denial.append([point.reason, point.count, point.amount, "Reason"])
        except Exception as e:
            self._logger.warning(f"Error exporting Denial Analytics: {str(e)}")
            ws_denial = wb.create_sheet("Denial Analytics")
            ws_denial.append(["Error", f"Failed to load Denial Analytics: {str(e)}"])

        try:
            # 6. Unbilled Claims Summary
            unbilled_data = await self._get_unbilled_claims_summary_use_case.execute(filters)
            ws_unbilled = wb.create_sheet("Unbilled Claims Summary")
            ws_unbilled.append(["Date", "Charts Open", "Ready to Bill", "Average Lag (Days)"])
            
            # Combine by date
            dates = {}
            for point in unbilled_data.provider_vs_charts_open:
                if point.date not in dates:
                    dates[point.date] = {}
                dates[point.date]["charts_open"] = point.value
            for point in unbilled_data.provider_vs_ready_to_bill:
                if point.date not in dates:
                    dates[point.date] = {}
                dates[point.date]["ready_to_bill"] = point.value
            for point in unbilled_data.provider_vs_average_lag:
                if point.date not in dates:
                    dates[point.date] = {}
                dates[point.date]["average_lag"] = point.value
            
            for date_val in sorted(dates.keys()):
                values = dates[date_val]
                ws_unbilled.append([
                    date_val,
                    values.get("charts_open", ""),
                    values.get("ready_to_bill", ""),
                    values.get("average_lag", ""),
                ])
        except Exception as e:
            self._logger.warning(f"Error exporting Unbilled Claims Summary: {str(e)}")
            ws_unbilled = wb.create_sheet("Unbilled Claims Summary")
            ws_unbilled.append(["Error", f"Failed to load Unbilled Claims Summary: {str(e)}"])

        # Style headers for all sheets
        header_font = Font(bold=True)
        for ws in wb.worksheets:
            if ws.max_row > 0:
                for cell in ws[1]:
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal="center")
                
                # Auto-adjust column widths
                for column in ws.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    ws.column_dimensions[column_letter].width = adjusted_width

        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"all_analytics_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
        return output.getvalue(), filename

    def _export_kpis_to_excel(self, data: Any) -> tuple[bytes, str]:
        """Export KPIs to Excel."""
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            # Fallback to CSV if openpyxl not available
            return self._export_kpis_to_csv(data)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "KPIs"

        # Header
        ws.append(["KPI Name", "Value", "Previous Value", "Change %", "Unit"])
        header_font = Font(bold=True)
        for cell in ws[1]:
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        # Data rows
        for kpi in data.kpis:
            ws.append(
                [
                    kpi.name,
                    kpi.value,
                    kpi.previous_value or "",
                    f"{kpi.change_percentage}%" if kpi.change_percentage else "",
                    kpi.unit or "",
                ]
            )

        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"kpis_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
        return output.getvalue(), filename

    def _export_financial_summarization_to_excel(self, data: Any) -> tuple[bytes, str]:
        """Export Financial Summarization to Excel."""
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            return self._export_financial_summarization_to_csv(data)

        wb = openpyxl.Workbook()
        wb.remove(wb.active)  # Remove default sheet

        # Sheet 1: Charges Over Time
        ws1 = wb.create_sheet("Charges Over Time")
        ws1.append(["Date", "Charges"])
        for point in data.charges:
            ws1.append([point.date, point.value])

        # Sheet 2: Payments Over Time
        ws2 = wb.create_sheet("Payments Over Time")
        ws2.append(["Date", "Payments"])
        for point in data.payments:
            ws2.append([point.date, point.value])

        # Sheet 3: Adjustments Over Time
        ws3 = wb.create_sheet("Adjustments Over Time")
        ws3.append(["Date", "Adjustments"])
        for point in data.adjustments:
            ws3.append([point.date, point.value])

        # Sheet 4: AR Balance Trend
        ws4 = wb.create_sheet("AR Balance Trend")
        ws4.append(["Date", "AR Balance"])
        for point in data.ar_balance_trend:
            ws4.append([point.date, point.value])

        # Sheet 5: Net Revenue
        ws5 = wb.create_sheet("Net Revenue")
        ws5.append(["Date", "Net Revenue"])
        for point in data.net_revenue:
            ws5.append([point.date, point.value])

        # Sheet 6: Payments by Payer
        ws6 = wb.create_sheet("Payments by Payer")
        ws6.append(["Payer", "Payments"])
        for point in data.payments_by_payer:
            ws6.append([point.payer, point.value])

        # Sheet 7: Charges by Payer
        ws7 = wb.create_sheet("Charges by Payer")
        ws7.append(["Payer", "Charges"])
        for point in data.charges_by_payer:
            ws7.append([point.payer, point.value])

        # Sheet 8: Collection Rate by Payer
        ws8 = wb.create_sheet("Collection Rate by Payer")
        ws8.append(["Payer", "Collection Rate %"])
        for point in data.collection_rate_by_payer:
            ws8.append([point.payer, point.value])

        # Sheet 9: Charges by Service Site
        ws9 = wb.create_sheet("Charges by Service Site")
        ws9.append(["Service Site", "Charges"])
        for point in data.charges_by_service_site:
            ws9.append([point.payer, point.value])  # Using 'payer' field for service site name

        # Sheet 10: Payments by Service Site
        ws10 = wb.create_sheet("Payments by Service Site")
        ws10.append(["Service Site", "Payments"])
        for point in data.payments_by_service_site:
            ws10.append([point.payer, point.value])  # Using 'payer' field for service site name

        # Sheet 11: Insights
        ws11 = wb.create_sheet("Insights")
        ws11.append(["Insight"])
        for insight in data.insights:
            ws11.append([insight])

        # Style headers
        header_font = Font(bold=True)
        for ws in wb.worksheets:
            for cell in ws[1]:
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

        # Auto-adjust column widths
        for ws in wb.worksheets:
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"financial_summarization_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
        return output.getvalue(), filename

    def _export_provider_performance_to_excel(self, data: Any) -> tuple[bytes, str]:
        """Export Provider Performance to Excel."""
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            return self._export_provider_performance_to_csv(data)

        wb = openpyxl.Workbook()
        wb.remove(wb.active)

        # Sheet 1: Visits
        ws1 = wb.create_sheet("Visits by Provider")
        ws1.append(["Provider", "Number of Visits"])
        for point in data.visits:
            ws1.append([point.provider, point.value])

        # Sheet 2: Revenue Per Visit
        ws2 = wb.create_sheet("Revenue Per Visit")
        ws2.append(["Provider", "Revenue Per Visit"])
        for point in data.revenue_per_visit:
            ws2.append([point.provider, point.value])

        # Sheet 3: GCR Percentage
        ws3 = wb.create_sheet("GCR % by Provider")
        ws3.append(["Provider", "GCR %"])
        for point in data.gcr_percentage:
            ws3.append([point.provider, point.value])

        # Style headers
        header_font = Font(bold=True)
        for ws in wb.worksheets:
            for cell in ws[1]:
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

        # Auto-adjust column widths
        for ws in wb.worksheets:
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"provider_performance_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
        return output.getvalue(), filename

    def _export_ar_ageing_to_excel(self, data: Any) -> tuple[bytes, str]:
        """Export AR Ageing to Excel (by range: 0-30, 31-60, ..., 365+)."""
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            return self._export_ar_ageing_to_csv(data)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "AR Ageing by Range"
        ws.append(["Range", "Insurance Amount", "Patient Amount"])
        for b in getattr(data, "ageing_buckets", []) or []:
            ws.append([b.range_label, b.insurance_amount, b.patient_amount])

        # Style headers
        header_font = Font(bold=True)
        for ws in wb.worksheets:
            for cell in ws[1]:
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

        # Auto-adjust column widths
        for sheet in wb.worksheets:
            for column in sheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except Exception:
                        pass
                adjusted_width = min(max_length + 2, 50)
                sheet.column_dimensions[column_letter].width = adjusted_width

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"ar_ageing_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
        return output.getvalue(), filename

    def _export_denial_analytics_to_excel(self, data: Any) -> tuple[bytes, str]:
        """Export Denial Analytics to Excel."""
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            return self._export_denial_analytics_to_csv(data)

        wb = openpyxl.Workbook()
        wb.remove(wb.active)

        # Sheet 1: Denial Trend
        ws1 = wb.create_sheet("Denial Trend")
        ws1.append(["Date", "Denial Count", "Denial Amount"])
        for point in data.denial_trend:
            ws1.append([point.date, point.denial_count, point.denial_amount])

        # Sheet 2: Denial Reasons
        ws2 = wb.create_sheet("Denial Reasons")
        ws2.append(["Reason", "Count", "Amount"])
        for point in data.denial_reasons:
            ws2.append([point.reason, point.count, point.amount])

        # Sheet 3: Insights
        ws3 = wb.create_sheet("Insights")
        ws3.append(["Insight"])
        for insight in data.insights:
            ws3.append([insight])

        # Style headers
        header_font = Font(bold=True)
        for ws in wb.worksheets:
            for cell in ws[1]:
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

        # Auto-adjust column widths
        for ws in wb.worksheets:
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"denial_analytics_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
        return output.getvalue(), filename

    def _export_unbilled_claims_summary_to_excel(self, data: Any) -> tuple[bytes, str]:
        """Export Unbilled Claims Summary to Excel."""
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            return self._export_unbilled_claims_summary_to_csv(data)

        wb = openpyxl.Workbook()
        wb.remove(wb.active)

        # Sheet 1: Charts Open Over Time (Monthly)
        ws1 = wb.create_sheet("Charts Open Over Time")
        ws1.append(["Date", "Charts Open"])
        for point in data.provider_vs_charts_open:
            ws1.append([point.date, point.value])

        # Sheet 2: Ready to Bill Over Time (Monthly)
        ws2 = wb.create_sheet("Ready to Bill Over Time")
        ws2.append(["Date", "Ready to Bill"])
        for point in data.provider_vs_ready_to_bill:
            ws2.append([point.date, point.value])

        # Sheet 3: Average Lag Over Time (Monthly)
        ws3 = wb.create_sheet("Average Lag Over Time")
        ws3.append(["Date", "Average Lag (Days)"])
        for point in data.provider_vs_average_lag:
            ws3.append([point.date, point.value])

        # Style headers
        header_font = Font(bold=True)
        for ws in wb.worksheets:
            for cell in ws[1]:
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

        # Auto-adjust column widths
        for ws in wb.worksheets:
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"unbilled_claims_summary_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
        return output.getvalue(), filename

    # CSV fallback methods (if openpyxl not available)
    def _export_kpis_to_csv(self, data: Any) -> tuple[bytes, str]:
        """Fallback: Export KPIs to CSV."""
        import csv

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["KPI Name", "Value", "Previous Value", "Change %", "Unit"])
        for kpi in data.kpis:
            writer.writerow(
                [
                    kpi.name,
                    kpi.value,
                    kpi.previous_value or "",
                    f"{kpi.change_percentage}%" if kpi.change_percentage else "",
                    kpi.unit or "",
                ]
            )
        filename = f"kpis_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue().encode("utf-8"), filename

    def _export_financial_summarization_to_csv(self, data: Any) -> tuple[bytes, str]:
        """Fallback: Export Financial Summarization to CSV."""
        import csv

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Type", "Date", "Value"])
        for point in data.charges:
            writer.writerow(["Charges", point.date, point.value])
        for point in data.payments:
            writer.writerow(["Payments", point.date, point.value])
        for point in data.adjustments:
            writer.writerow(["Adjustments", point.date, point.value])
        filename = f"financial_summarization_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue().encode("utf-8"), filename

    def _export_provider_performance_to_csv(self, data: Any) -> tuple[bytes, str]:
        """Fallback: Export Provider Performance to CSV."""
        import csv

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Provider", "Visits", "Revenue Per Visit", "GCR %"])
        providers = {}
        for point in data.visits:
            providers[point.provider] = {"visits": point.value}
        for point in data.revenue_per_visit:
            if point.provider not in providers:
                providers[point.provider] = {}
            providers[point.provider]["revenue"] = point.value
        for point in data.gcr_percentage:
            if point.provider not in providers:
                providers[point.provider] = {}
            providers[point.provider]["gcr"] = point.value
        for provider, values in providers.items():
            writer.writerow(
                [
                    provider,
                    values.get("visits", ""),
                    values.get("revenue", ""),
                    values.get("gcr", ""),
                ]
            )
        filename = f"provider_performance_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue().encode("utf-8"), filename

    def _export_ar_ageing_to_csv(self, data: Any) -> tuple[bytes, str]:
        """Export AR Ageing to CSV (by range: 0-30, 31-60, ..., 365+)."""
        import csv

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Range", "Insurance Amount", "Patient Amount"])
        for b in getattr(data, "ageing_buckets", []) or []:
            writer.writerow([b.range_label, b.insurance_amount, b.patient_amount])
        filename = f"ar_ageing_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue().encode("utf-8"), filename

    def _export_denial_analytics_to_csv(self, data: Any) -> tuple[bytes, str]:
        """Fallback: Export Denial Analytics to CSV."""
        import csv

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Date", "Denial Count", "Denial Amount", "Reason"])
        for point in data.denial_trend:
            writer.writerow([point.date, point.denial_count, point.denial_amount, ""])
        for point in data.denial_reasons:
            writer.writerow(["", "", "", point.reason])
        filename = f"denial_analytics_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue().encode("utf-8"), filename

    def _export_unbilled_claims_summary_to_csv(self, data: Any) -> tuple[bytes, str]:
        """Fallback: Export Unbilled Claims Summary to CSV."""
        import csv

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Date", "Charts Open", "Ready to Bill", "Average Lag"])
        dates = {}
        for point in data.provider_vs_charts_open:
            if point.date not in dates:
                dates[point.date] = {}
            dates[point.date]["charts_open"] = point.value
        for point in data.provider_vs_ready_to_bill:
            if point.date not in dates:
                dates[point.date] = {}
            dates[point.date]["ready_to_bill"] = point.value
        for point in data.provider_vs_average_lag:
            if point.date not in dates:
                dates[point.date] = {}
            dates[point.date]["average_lag"] = point.value
        for date_val, values in sorted(dates.items()):
            writer.writerow(
                [
                    date_val,
                    values.get("charts_open", ""),
                    values.get("ready_to_bill", ""),
                    values.get("average_lag", ""),
                ]
            )
        filename = f"unbilled_claims_summary_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
        return output.getvalue().encode("utf-8"), filename

