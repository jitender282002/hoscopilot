"""EHR Integration service."""
from __future__ import annotations

from typing import Any


class EHRIntegrationService:
    """EHR Integration service providing a unified interface for EHR operations."""

    def __init__(
        self,
        create_integration: Any,
        get_integration: Any,
        update_integration: Any,
        delete_integration: Any,
        test_connection: Any,
        create_mapping: Any,
        get_mappings: Any,
        update_mapping: Any,
        delete_mapping: Any,
        logger: Any,
    ):
        self.create_integration = create_integration
        self.get_integration = get_integration
        self.update_integration = update_integration
        self.delete_integration = delete_integration
        self.test_connection = test_connection
        self.create_mapping = create_mapping
        self.get_mappings = get_mappings
        self.update_mapping = update_mapping
        self.delete_mapping = delete_mapping
        self.logger = logger
