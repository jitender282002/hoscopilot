"""Escalation Rules module container.

This container provides all dependencies related to escalation rules,
including repositories, services, and use cases following Clean Architecture
and Domain-Driven Design principles.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.domain.escalation_rules.entities import EscalationRule, EscalationCondition

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class AuditLogger(Protocol):
    """Protocol defining the audit logger interface."""

    async def log_event(
        self, event_type: str, user_id: str, details: Dict[str, Any]
    ) -> None:
        ...


@runtime_checkable
class EscalationRulesRepository(Protocol):
    """Protocol for Escalation Rules repository operations."""

    async def create(self, rule: EscalationRule) -> EscalationRule:
        ...

    async def get_by_id(self, rule_id: str) -> Optional[EscalationRule]:
        ...  # UUID string

    async def find_by_organization_id(self, org_id: int) -> List[EscalationRule]:
        ...  # int org_id

    async def find_active_rules(self) -> List[EscalationRule]:
        ...

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[EscalationRule]:
        ...

    async def update(self, rule: EscalationRule) -> EscalationRule:
        ...

    async def delete(self, rule_id: str) -> bool:
        ...

    async def list_rules(self, filters: Dict[str, Any]) -> List[EscalationRule]:
        ...

    async def get_active_rules(self) -> List[EscalationRule]:
        ...

    async def evaluate_rule(self, rule_id: str, context: Dict[str, Any]) -> bool:
        ...


@runtime_checkable
class EscalationConditionRepository(Protocol):
    """Protocol for Escalation Condition repository operations."""

    async def create_condition(
        self, condition: EscalationCondition
    ) -> EscalationCondition:
        ...

    async def get_conditions_by_rule(self, rule_id: str) -> List[EscalationCondition]:
        ...

    async def update_condition(self, condition: EscalationCondition) -> None:
        ...

    async def delete_condition(self, condition_id: str) -> None:
        ...


@runtime_checkable
class EscalationRulesService(Protocol):
    """Protocol for Escalation Rules service operations."""

    async def create_rule(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_rule(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def update_rule(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def delete_rule(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def evaluate_rule(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def create_condition(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_conditions(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def update_condition(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def delete_condition(self, *args: Any, **kwargs: Any) -> Any:
        ...


class EscalationRulesContainer(BaseContainer):
    """Escalation Rules feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for escalation rules,
    including repositories, services, and use cases, following Clean Architecture
    and Domain-Driven Design principles.

    Dependencies are organized by their role in the application architecture:
    - Repositories: Data access layer
    - Services: Domain services
    - Use Cases: Application-specific operations
    """

    # ========================================================================
    # Module-Specific Dependencies (not in BaseContainer)
    # ========================================================================
    settings = providers.Dependency()
    """Application settings provider.
    
    Expected to provide:
    - ESCALATION_RULES_MAX_LEVELS: Maximum escalation levels
    - ESCALATION_RULES_TIMEOUT: Default timeout for escalations
    - ESCALATION_RULES_BATCH_SIZE: Batch size for bulk operations
    - ESCALATION_RULES_EVALUATION_INTERVAL: Interval for rule evaluation
    """

    # audit_logger = BaseContainer.audit_logger
    """Audit logging service for security-relevant events.
    
    Implements the AuditLogger protocol with the following method:
    - log_event(event_type: str, user_id: str, details: dict[str, Any]) -> None
    """

    # ========================================================================
    # Repositories
    # ========================================================================
    escalation_rules_repository = providers.Dependency(
        instance_of=EscalationRulesRepository
    )
    """Escalation Rules repository."""

    escalation_condition_repository = providers.Dependency(
        instance_of=EscalationConditionRepository
    )
    """Escalation Condition repository."""

    # ========================================================================
    # Use Cases
    # ========================================================================
    # Rule Management
    # ========================================================================
    # Use Cases
    # ========================================================================
    # Rule Management
    create_escalation_rule = providers.Factory(
        "app.application.escalation_rules.use_cases.create_escalation_rule.CreateEscalationRuleUseCase",
        escalation_rules_repository=escalation_rules_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
        escalation_condition_repository=escalation_condition_repository,
        settings=settings,
    )

    get_escalation_rule = providers.Factory(
        "app.application.escalation_rules.use_cases.get_escalation_rule.GetEscalationRuleUseCase",
        escalation_rules_repository=escalation_rules_repository,
        logger=BaseContainer.logger,
    )

    list_escalation_rules = providers.Factory(
        "app.application.escalation_rules.use_cases.list_escalation_rules.ListEscalationRulesUseCase",
        escalation_rules_repository=escalation_rules_repository,
        logger=BaseContainer.logger,
    )

    test_escalation_rule = providers.Factory(
        "app.application.escalation_rules.use_cases.test_escalation_rule.TestEscalationRuleUseCase",
        escalation_rules_repository=escalation_rules_repository,
        logger=BaseContainer.logger,
    )

    update_escalation_rule = providers.Factory(
        "app.application.escalation_rules.use_cases.update_escalation_rule.UpdateEscalationRuleUseCase",
        escalation_rules_repository=escalation_rules_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    delete_escalation_rule = providers.Factory(
        "app.application.escalation_rules.use_cases.delete_escalation_rule.DeleteEscalationRuleUseCase",
        escalation_rules_repository=escalation_rules_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    # Condition Management

    create_escalation_condition = providers.Factory(
        "app.application.escalation_rules.use_cases.create_condition.CreateEscalationConditionUseCase",
        escalation_condition_repository=escalation_condition_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    get_escalation_conditions = providers.Factory(
        "app.application.escalation_rules.use_cases.get_conditions.GetEscalationConditionsUseCase",
        escalation_condition_repository=escalation_condition_repository,
        logger=BaseContainer.logger,
    )

    update_escalation_condition = providers.Factory(
        "app.application.escalation_rules.use_cases.update_condition.UpdateEscalationConditionUseCase",
        escalation_condition_repository=escalation_condition_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    delete_escalation_condition = providers.Factory(
        "app.application.escalation_rules.use_cases.delete_condition.DeleteEscalationConditionUseCase",
        escalation_condition_repository=escalation_condition_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    # Rule Evaluation
    evaluate_escalation_rule = providers.Factory(
        "app.application.escalation_rules.use_cases.evaluate_escalation_rule.EvaluateEscalationRuleUseCase",
        escalation_rules_repository=escalation_rules_repository,
        escalation_condition_repository=escalation_condition_repository,
        logger=BaseContainer.logger,
    )
    """Evaluate an escalation rule against given context.
    
    Dependencies:
    - escalation_rules_repository: For rule evaluation
    - escalation_condition_repository: For condition evaluation
    - logger: For application logging
    """

    # Condition Management
    create_escalation_condition = providers.Factory(
        "app.application.escalation_rules.use_cases.create_condition.CreateEscalationConditionUseCase",
        escalation_condition_repository=escalation_condition_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Create a new escalation condition.
    
    Dependencies:
    - escalation_condition_repository: For condition storage
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    get_escalation_conditions = providers.Factory(
        "app.application.escalation_rules.use_cases.get_conditions.GetEscalationConditionsUseCase",
        escalation_condition_repository=escalation_condition_repository,
        logger=BaseContainer.logger,
    )
    """Get conditions for an escalation rule.
    
    Dependencies:
    - escalation_condition_repository: For condition retrieval
    - logger: For application logging
    """

    update_escalation_condition = providers.Factory(
        "app.application.escalation_rules.use_cases.update_condition.UpdateEscalationConditionUseCase",
        escalation_condition_repository=escalation_condition_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Update an escalation condition.
    
    Dependencies:
    - escalation_condition_repository: For condition updates
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    delete_escalation_condition = providers.Factory(
        "app.application.escalation_rules.use_cases.delete_condition.DeleteEscalationConditionUseCase",
        escalation_condition_repository=escalation_condition_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Delete an escalation condition.
    
    Dependencies:
    - escalation_condition_repository: For condition deletion
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    escalation_rules_service = providers.Factory(
        "app.application.escalation_rules.services.EscalationRulesService",
        create_rule=create_escalation_rule,
        get_rule=get_escalation_rule,
        update_rule=update_escalation_rule,
        delete_rule=delete_escalation_rule,
        evaluate_rule=evaluate_escalation_rule,
        create_condition=create_escalation_condition,
        get_conditions=get_escalation_conditions,
        update_condition=update_escalation_condition,
        delete_condition=delete_escalation_condition,
        logger=BaseContainer.logger,
    )
    """Escalation Rules service providing a unified interface for rule operations."""

    # ========================================================================
    # Compatibility Aliases
    # ========================================================================
    # For backward compatibility
    repository = escalation_rules_repository
    service = escalation_rules_service
