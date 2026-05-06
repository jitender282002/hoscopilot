"""DTOs for Audit Security Event module."""

from .request import (
    ListSecurityEventsDTO,
    GetSecurityEventDTO,
    CreateSecurityEventDTO,
    SearchSecurityEventsDTO,
    AcknowledgeSecurityEventDTO,
)

from .response import (
    SecurityEventResponseDTO,
    SecurityEventListResponseDTO,
    CreateSecurityEventResponseDTO,
    AcknowledgeSecurityEventResponseDTO,
    SecurityEventStatsResponseDTO,
    SecurityEventAlertDTO,
)

__all__ = [
    # Request DTOs
    "ListSecurityEventsDTO",
    "GetSecurityEventDTO",
    "CreateSecurityEventDTO",
    "SearchSecurityEventsDTO",
    "AcknowledgeSecurityEventDTO",
    # Response DTOs
    "SecurityEventResponseDTO",
    "SecurityEventListResponseDTO",
    "CreateSecurityEventResponseDTO",
    "AcknowledgeSecurityEventResponseDTO",
    "SecurityEventStatsResponseDTO",
    "SecurityEventAlertDTO",
]
