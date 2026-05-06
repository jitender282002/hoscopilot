"""DTOs for Security Logs module."""

from .request import (
    CreateSecurityLogDTO,
    GetSecurityLogDTO,
    ListSecurityLogsDTO,
    DeleteSecurityLogDTO,
    SearchSecurityLogsDTO,
)

from .response import (
    SecurityLogResponseDTO,
    SecurityLogListResponseDTO,
    CreateSecurityLogResponseDTO,
    DeleteSecurityLogResponseDTO,
    SearchSecurityLogsResponseDTO,
    SecurityLogStatsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreateSecurityLogDTO",
    "GetSecurityLogDTO",
    "ListSecurityLogsDTO",
    "DeleteSecurityLogDTO",
    "SearchSecurityLogsDTO",
    # Response DTOs
    "SecurityLogResponseDTO",
    "SecurityLogListResponseDTO",
    "CreateSecurityLogResponseDTO",
    "DeleteSecurityLogResponseDTO",
    "SearchSecurityLogsResponseDTO",
    "SecurityLogStatsResponseDTO",
]
