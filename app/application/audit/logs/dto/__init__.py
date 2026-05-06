"""DTOs for Audit Logs module."""

from .request import (
    CreateAuditLogDTO,
    GetAuditLogDTO,
    ListAuditLogsDTO,
    DeleteAuditLogDTO,
    SearchAuditLogsDTO,
)

from .response import (
    AuditLogResponseDTO,
    AuditLogListResponseDTO,
    CreateAuditLogResponseDTO,
    DeleteAuditLogResponseDTO,
    SearchAuditLogsResponseDTO,
    AuditLogStatsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreateAuditLogDTO",
    "GetAuditLogDTO",
    "ListAuditLogsDTO",
    "DeleteAuditLogDTO",
    "SearchAuditLogsDTO",
    # Response DTOs
    "AuditLogResponseDTO",
    "AuditLogListResponseDTO",
    "CreateAuditLogResponseDTO",
    "DeleteAuditLogResponseDTO",
    "SearchAuditLogsResponseDTO",
    "AuditLogStatsResponseDTO",
]
