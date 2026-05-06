"""Analytics response DTOs."""

from datetime import date as date_type, datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, ConfigDict


class UserRoleStatsDTO(BaseModel):
    """User statistics by role."""

    role: str = Field(..., description="User role")
    count: int = Field(..., description="Number of users with this role")


class UserStatusStatsDTO(BaseModel):
    """User statistics by status."""

    status: str = Field(..., description="User status")
    count: int = Field(..., description="Number of users with this status")


class AdminUserAnalyticsDTO(BaseModel):
    """Admin user analytics."""

    total_count: int = Field(..., description="Total number of admin users")
    active_count: int = Field(..., description="Number of active admin users")
    inactive_count: int = Field(..., description="Number of inactive admin users")
    by_role: List[UserRoleStatsDTO] = Field(
        default_factory=list, description="User counts by role"
    )
    recently_logged_in: int = Field(
        ..., description="Number of users who logged in within last 7 days"
    )


class OrgUserAnalyticsDTO(BaseModel):
    """Organization user analytics."""

    total_count: int = Field(..., description="Total number of org users")
    active_count: int = Field(..., description="Number of active org users")
    inactive_count: int = Field(..., description="Number of inactive org users")
    by_role: List[UserRoleStatsDTO] = Field(
        default_factory=list, description="User counts by role"
    )
    by_status: List[UserStatusStatsDTO] = Field(
        default_factory=list, description="User counts by status"
    )
    recently_logged_in: int = Field(
        ..., description="Number of users who logged in within last 7 days"
    )


class UserAnalyticsDTO(BaseModel):
    """Combined user analytics."""

    admin_users: AdminUserAnalyticsDTO = Field(..., description="Admin user statistics")
    org_users: OrgUserAnalyticsDTO = Field(..., description="Organization user statistics")
    total_users: int = Field(..., description="Total number of all users")
    total_active_users: int = Field(..., description="Total number of active users")


class OrganizationStatusStatsDTO(BaseModel):
    """Organization statistics by status."""

    status: str = Field(..., description="Organization status")
    count: int = Field(..., description="Number of organizations with this status")


class OrganizationAnalyticsDTO(BaseModel):
    """Organization analytics."""

    total_count: int = Field(..., description="Total number of organizations")
    active_count: int = Field(..., description="Number of active organizations")
    by_status: List[OrganizationStatusStatsDTO] = Field(
        default_factory=list, description="Organization counts by status"
    )
    total_users_across_orgs: int = Field(
        ..., description="Total number of users across all organizations"
    )
    avg_users_per_org: float = Field(
        ..., description="Average number of users per organization"
    )
    recently_created: int = Field(
        ..., description="Number of organizations created in last 30 days"
    )


class AuditLogStatsDTO(BaseModel):
    """Audit log statistics."""

    total_logs: int = Field(..., description="Total number of audit logs")
    logs_last_24h: int = Field(..., description="Number of logs in last 24 hours")
    logs_last_7d: int = Field(..., description="Number of logs in last 7 days")
    logs_last_30d: int = Field(..., description="Number of logs in last 30 days")
    by_action: Dict[str, int] = Field(
        default_factory=dict, description="Log counts by action type"
    )
    by_severity: Dict[str, int] = Field(
        default_factory=dict, description="Log counts by severity"
    )


class SecurityLogStatsDTO(BaseModel):
    """Security log statistics."""

    total_logs: int = Field(..., description="Total number of security logs")
    logs_last_24h: int = Field(..., description="Number of logs in last 24 hours")
    logs_last_7d: int = Field(..., description="Number of logs in last 7 days")
    logs_last_30d: int = Field(..., description="Number of logs in last 30 days")
    by_event_type: Dict[str, int] = Field(
        default_factory=dict, description="Log counts by event type"
    )


class IntegrationStatsDTO(BaseModel):
    """EHR integration statistics."""

    total_integrations: int = Field(..., description="Total number of integrations")
    active_integrations: int = Field(..., description="Number of active integrations")
    by_status: Dict[str, int] = Field(
        default_factory=dict, description="Integration counts by status"
    )
    recently_synced: int = Field(
        ..., description="Number of integrations synced in last 24 hours"
    )


class NotificationStatsDTO(BaseModel):
    """Notification statistics."""

    total_notifications: int = Field(..., description="Total number of notifications")
    notifications_last_24h: int = Field(
        ..., description="Number of notifications in last 24 hours"
    )
    notifications_last_7d: int = Field(
        ..., description="Number of notifications in last 7 days"
    )
    by_type: Dict[str, int] = Field(
        default_factory=dict, description="Notification counts by type"
    )


class GeneralStatisticsDTO(BaseModel):
    """General system statistics."""

    audit_logs: AuditLogStatsDTO = Field(..., description="Audit log statistics")
    security_logs: SecurityLogStatsDTO = Field(..., description="Security log statistics")
    integrations: IntegrationStatsDTO = Field(..., description="Integration statistics")
    notifications: NotificationStatsDTO = Field(..., description="Notification statistics")


class AnalyticsResponseDTO(BaseModel):
    """Complete analytics response."""

    users: UserAnalyticsDTO = Field(..., description="User analytics")
    organizations: OrganizationAnalyticsDTO = Field(..., description="Organization analytics")
    statistics: GeneralStatisticsDTO = Field(..., description="General statistics")
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(datetime.timezone.utc), description="When analytics were generated"
    )


# Aprima Analytics DTOs

class KPIDTO(BaseModel):
    """Key Performance Indicator data."""

    name: str = Field(..., description="KPI name")
    value: float = Field(..., description="KPI value")
    previous_value: Optional[float] = Field(None, description="Previous period value")
    change_percentage: Optional[float] = Field(
        None, description="Percentage change from previous period"
    )
    unit: Optional[str] = Field(None, description="Unit of measurement (e.g., $, %, Days)")


class KPIsResponseDTO(BaseModel):
    """Response for KPIs endpoint."""

    kpis: List[KPIDTO] = Field(..., description="List of KPIs")
    period_start: Optional[date_type] = Field(None, description="Period start date")
    period_end: Optional[date_type] = Field(None, description="Period end date")
    current_unit: Optional[str] = Field(
        "USD",
        description="Currency unit for amount KPIs (e.g. Total Charges, Payments, AR Balance)",
    )


class TimeSeriesDataPointDTO(BaseModel):
    """Data point for time series charts."""

    date: date_type = Field(..., description="Date")
    value: float = Field(..., description="Value for this date")
    
    model_config = ConfigDict(from_attributes=True)


class ProviderDataPointDTO(BaseModel):
    """Data point for provider-based charts."""

    provider: str = Field(..., description="Provider name")
    value: float = Field(..., description="Value for this provider")


class PayerDataPointDTO(BaseModel):
    """Data point for payer-based charts."""

    payer: str = Field(..., description="Payer name")
    value: float = Field(..., description="Value for this payer")


class UnbilledClaimSummaryResponseDTO(BaseModel):
    """Response for unbilled claim summary."""

    provider_vs_charts_open: List[TimeSeriesDataPointDTO] = Field(
        ..., description="Charts Open over time (monthly)"
    )
    provider_vs_ready_to_bill: List[TimeSeriesDataPointDTO] = Field(
        ..., description="Ready to Bill over time (monthly)"
    )
    provider_vs_average_lag: List[TimeSeriesDataPointDTO] = Field(
        ..., description="Average Lag over time (monthly)"
    )


class DenialTrendDTO(BaseModel):
    """Denial trend data point."""

    date: date_type = Field(..., description="Date")
    denial_count: int = Field(..., description="Number of denials")
    denial_amount: float = Field(..., description="Total denial amount")


class DenialReasonDTO(BaseModel):
    """Denial reason data."""

    reason: str = Field(..., description="Denial reason")
    count: int = Field(..., description="Number of denials")
    amount: float = Field(..., description="Total denial amount")


class DenialAnalyticsResponseDTO(BaseModel):
    """Response for denial analytics."""

    denial_trend: List[DenialTrendDTO] = Field(..., description="Denial trend over time")
    denial_reasons: List[DenialReasonDTO] = Field(..., description="Denial reasons breakdown")
    insights: List[str] = Field(default_factory=list, description="AI-generated insights")
    current_unit: Optional[str] = Field(
        "USD",
        description="Currency unit for denial_amount and amount fields",
    )


class FinancialSummarizationResponseDTO(BaseModel):
    """Response for financial summarization."""

    charges: List[TimeSeriesDataPointDTO] = Field(..., description="Charges over time")
    payments: List[TimeSeriesDataPointDTO] = Field(..., description="Payments over time")
    adjustments: List[TimeSeriesDataPointDTO] = Field(
        ..., description="Adjustments over time"
    )
    ar_balance_trend: List[TimeSeriesDataPointDTO] = Field(
        ..., description="AR balance trend over time"
    )
    net_revenue: List[TimeSeriesDataPointDTO] = Field(
        ..., description="Net revenue (charges - adjustments) over time"
    )
    payments_by_payer: List[PayerDataPointDTO] = Field(
        ..., description="Payments grouped by payer"
    )
    charges_by_payer: List[PayerDataPointDTO] = Field(
        ..., description="Charges grouped by payer"
    )
    collection_rate_by_payer: List[PayerDataPointDTO] = Field(
        ..., description="Collection rate (payments/charges) by payer"
    )
    charges_by_service_site: List[PayerDataPointDTO] = Field(
        default_factory=list, description="Charges grouped by service site"
    )
    payments_by_service_site: List[PayerDataPointDTO] = Field(
        default_factory=list, description="Payments grouped by service site"
    )
    insights: List[str] = Field(default_factory=list, description="AI-generated insights")
    current_unit: Optional[str] = Field(
        "USD",
        description="Currency unit for all amount fields (charges, payments, adjustments, balances, revenue)",
    )


class ProviderPerformanceResponseDTO(BaseModel):
    """Response for provider performance."""

    visits: List[ProviderDataPointDTO] = Field(..., description="Number of visits per provider")
    revenue_per_visit: List[ProviderDataPointDTO] = Field(
        ..., description="Revenue per visit by provider"
    )
    gcr_percentage: List[ProviderDataPointDTO] = Field(
        ..., description="Gross Collection Rate % by provider"
    )
    current_unit: Optional[str] = Field(
        "USD",
        description="Currency unit for revenue_per_visit amounts",
    )


class AppointmentListItemDTO(BaseModel):
    """Single appointment with resolved status and type names."""

    appointmentuid: Optional[str] = None
    startdatetime: Optional[str] = None
    enddatetime: Optional[str] = None
    status_name: Optional[str] = None
    type_name: Optional[str] = None
    provideruid: Optional[str] = None
    patientuid: Optional[str] = None
    servicesiteuid: Optional[str] = None


class AppointmentListResponseDTO(BaseModel):
    """Appointment list with resolved status/type from aprima_list_appointment_status and aprima_list_appointment_type."""

    appointments: List[AppointmentListItemDTO] = Field(default_factory=list)
    total: int = Field(0, description="Total count returned")


class ARAgeingBucketDTO(BaseModel):
    """AR ageing amount for a single age bucket (e.g. 0-30 days, 31-60 days)."""

    range_label: str = Field(
        ...,
        description="Bucket label: 0-30, 31-60, 61-90, 91-120, 121-180, 181-365, 365+",
    )
    days_min: int = Field(..., description="Inclusive min days in bucket")
    days_max: Optional[int] = Field(
        None,
        description="Inclusive max days in bucket; null for 365+ (open-ended)",
    )
    insurance_amount: float = Field(0.0, description="Total insurance AR in this bucket")
    patient_amount: float = Field(0.0, description="Total patient AR in this bucket")


class ARAgeingResponseDTO(BaseModel):
    """Response for AR Ageing. Insurance and patient ageing by range (0-30, 31-60, ..., 365+), overall data from month start of earliest data through today."""

    ageing_buckets: List[ARAgeingBucketDTO] = Field(
        ...,
        description="AR amounts by age bucket: 0-30, 31-60, 61-90, 91-120, 121-180, 181-365, 365+. Each bucket has insurance_amount and patient_amount.",
    )
    current_unit: Optional[str] = Field(
        "USD",
        description="Currency unit for insurance_amount and patient_amount in ageing_buckets",
    )

