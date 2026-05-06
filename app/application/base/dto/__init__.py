"""DTOs for Base module."""

from .request import (
    CreateBaseDTO,
    UpdateBaseDTO,
    GetBaseDTO,
    ListBasesDTO,
    DeleteBaseDTO,
    ActivateBaseDTO,
    DeactivateBaseDTO,
    ValidateBaseDTO,
)

from .response import (
    BaseResponseDTO,
    BaseListResponseDTO,
    CreateBaseResponseDTO,
    UpdateBaseResponseDTO,
    DeleteBaseResponseDTO,
    ActivateBaseResponseDTO,
    DeactivateBaseResponseDTO,
    ValidateBaseResponseDTO,
    BaseStatsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreateBaseDTO",
    "UpdateBaseDTO",
    "GetBaseDTO",
    "ListBasesDTO",
    "DeleteBaseDTO",
    "ActivateBaseDTO",
    "DeactivateBaseDTO",
    "ValidateBaseDTO",
    # Response DTOs
    "BaseResponseDTO",
    "BaseListResponseDTO",
    "CreateBaseResponseDTO",
    "UpdateBaseResponseDTO",
    "DeleteBaseResponseDTO",
    "ActivateBaseResponseDTO",
    "DeactivateBaseResponseDTO",
    "ValidateBaseResponseDTO",
    "BaseStatsResponseDTO",
]
