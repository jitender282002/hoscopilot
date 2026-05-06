"""Escalation Rules Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.escalation_rules.entities import EscalationRule, EscalationCondition


class EscalationRulesRepositoryInterface(ABC):
    """Repository interface for escalation rules."""

    @abstractmethod
    async def create(self, rule: EscalationRule) -> EscalationRule:
        """Create a new escalation rule."""
        pass

    @abstractmethod
    async def get_by_id(self, rule_id: str) -> Optional[EscalationRule]:
        """Get escalation rule by ID."""
        pass

    @abstractmethod
    async def find_by_organization_id(self, org_id: str) -> List[EscalationRule]:
        """Find escalation rules by organization ID."""
        pass

    @abstractmethod
    async def find_active_rules(self) -> List[EscalationRule]:
        """Find active escalation rules."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[EscalationRule]:
        """List all escalation rules with pagination."""
        pass

    @abstractmethod
    async def update(self, rule: EscalationRule) -> EscalationRule:
        """Update an existing escalation rule."""
        pass

    @abstractmethod
    async def delete(self, rule_id: str) -> bool:
        """Delete an escalation rule."""
        pass


class EscalationConditionRepositoryInterface(ABC):
    """Repository interface for escalation conditions."""

    @abstractmethod
    async def create_condition(
        self, condition: EscalationCondition
    ) -> EscalationCondition:
        """Create a new escalation condition."""
        pass

    @abstractmethod
    async def get_conditions_by_rule(self, rule_id: str) -> List[EscalationCondition]:
        """Get conditions for an escalation rule."""
        pass

    @abstractmethod
    async def get_condition(self, condition_id: str) -> Optional[EscalationCondition]:
        """Get condition by ID."""
        pass

    @abstractmethod
    async def update_condition(
        self, condition: EscalationCondition
    ) -> EscalationCondition:
        """Update an existing escalation condition."""
        pass

    @abstractmethod
    async def delete_condition(self, condition_id: str) -> bool:
        """Delete an escalation condition."""
        pass
