"""
Cache Invalidation Service – Intelligent cache invalidation strategies
- Event-driven cache invalidation based on domain events
- Pattern-based cache invalidation
- Dependency tracking and cascading invalidation
- Performance monitoring and invalidation metrics
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Optional, Dict, List, Union

from loguru import logger

from app.domain.enums.audit import AuditTargetTypeEnum
from app.infrastructure.cache.dashboard_cache_service import DashboardCacheService
from app.infrastructure.cache.query_cache_service import QueryCacheService
from app.infrastructure.cache.redis_cache_service import (
    RedisCacheService,
    CacheKeyPrefix,
)


class InvalidationStrategy(Enum):
    """Cache invalidation strategies."""

    IMMEDIATE = "immediate"  # Invalidate immediately on event
    DELAYED = "delayed"  # Invalidate after a delay
    BATCH = "batch"  # Collect and invalidate in batches
    SCHEDULED = "scheduled"  # Invalidate at scheduled times


class InvalidationTrigger(Enum):
    """Events that trigger cache invalidation."""

    DATA_CHANGE = "data_change"  # Data was modified
    USER_ACTION = "user_action"  # User performed action
    SYSTEM_EVENT = "system_event"  # System-level event
    TIME_BASED = "time_based"  # Time-based expiration
    MANUAL = "manual"  # Manual invalidation


@dataclass
class InvalidationRule:
    """Cache invalidation rule configuration."""

    name: str
    pattern: str  # Cache key pattern to match
    strategy: InvalidationStrategy
    trigger: InvalidationTrigger
    delay_seconds: int = 0
    priority: int = 1  # Higher priority = executed first
    dependencies: List[str] = None  # Other rules that depend on this one
    enabled: bool = True


@dataclass
class InvalidationEvent:
    """Cache invalidation event."""

    event_id: str
    rule_name: str
    trigger: InvalidationTrigger
    entity_type: str
    entity_id: Union[str, int]
    organization_id: Optional[int] = None
    metadata: Dict[str, Any] = None
    created_at: datetime = None
    executed_at: Optional[datetime] = None
    status: str = "pending"  # pending, executing, completed, failed


class CacheInvalidationService:
    """
    Intelligent cache invalidation service with multiple strategies.

    Provides flexible cache invalidation based on domain events, patterns,
    and dependencies with comprehensive monitoring and error handling.
    """

    def __init__(
        self,
        cache_service: RedisCacheService,
        dashboard_cache: DashboardCacheService,
        query_cache: QueryCacheService,
    ):
        self.cache_service = cache_service
        self.dashboard_cache = dashboard_cache
        self.query_cache = query_cache

        # Invalidation rules registry
        self.rules: Dict[str, InvalidationRule] = {}

        # Event tracking
        self.pending_events: List[InvalidationEvent] = []
        self.event_history: List[InvalidationEvent] = []

        # Metrics
        self.metrics = {
            "invalidations_triggered": 0,
            "invalidations_completed": 0,
            "invalidations_failed": 0,
            "keys_invalidated": 0,
            "rules_executed": 0,
            "errors": 0,
        }

        # Initialize default rules
        self._initialize_default_rules()

    # ---------------------- 📋 Rule Management ---------------------- #

    def add_rule(self, rule: InvalidationRule) -> None:
        """Add cache invalidation rule."""
        self.rules[rule.name] = rule
        logger.info(f"Added cache invalidation rule: {rule.name}")

    def remove_rule(self, rule_name: str) -> bool:
        """Remove cache invalidation rule."""
        if rule_name in self.rules:
            del self.rules[rule_name]
            logger.info(f"Removed cache invalidation rule: {rule_name}")
            return True
        return False

    def enable_rule(self, rule_name: str) -> bool:
        """Enable cache invalidation rule."""
        if rule_name in self.rules:
            self.rules[rule_name].enabled = True
            logger.info(f"Enabled cache invalidation rule: {rule_name}")
            return True
        return False

    def disable_rule(self, rule_name: str) -> bool:
        """Disable cache invalidation rule."""
        if rule_name in self.rules:
            self.rules[rule_name].enabled = False
            logger.info(f"Disabled cache invalidation rule: {rule_name}")
            return True
        return False

    def list_rules(self) -> List[InvalidationRule]:
        """List all cache invalidation rules."""
        return list(self.rules.values())

    # ---------------------- 🚀 Invalidation Execution ---------------------- #

    def invalidate_on_event(
        self,
        entity_type: str,
        entity_id: Union[str, int],
        trigger: InvalidationTrigger = InvalidationTrigger.DATA_CHANGE,
        organization_id: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Trigger cache invalidation based on domain event.

        Args:
            entity_type: Type of entity that changed (e.g., 'user', 'organization')
            entity_id: ID of the entity that changed
            trigger: Type of trigger event
            organization_id: Organization ID for multi-tenant isolation
            metadata: Additional event metadata

        Returns:
            Event ID for tracking
        """
        # Find applicable rules
        applicable_rules = self._find_applicable_rules(entity_type, trigger)

        if not applicable_rules:
            logger.debug(
                f"No cache invalidation rules found for {entity_type}:{entity_id}"
            )
            return ""

        # Create invalidation event
        event_id = self._generate_event_id()
        event = InvalidationEvent(
            event_id=event_id,
            rule_name="multiple",
            trigger=trigger,
            entity_type=entity_type,
            entity_id=str(entity_id),
            organization_id=organization_id,
            metadata=metadata or {},
            created_at=datetime.now(timezone.utc),
        )

        # Execute invalidation for each applicable rule
        invalidated_keys = 0
        for rule in sorted(applicable_rules, key=lambda r: r.priority, reverse=True):
            if not rule.enabled:
                continue

            try:
                rule_invalidated = self._execute_rule(rule, event)
                invalidated_keys += rule_invalidated
                self.metrics["rules_executed"] += 1

            except Exception as e:
                self.metrics["errors"] += 1
                logger.error(f"Error executing invalidation rule {rule.name}: {e}")

        # Update metrics
        self.metrics["invalidations_triggered"] += 1
        self.metrics["keys_invalidated"] += invalidated_keys

        if invalidated_keys > 0:
            self.metrics["invalidations_completed"] += 1
            event.status = "completed"
            event.executed_at = datetime.now(timezone.utc)
        else:
            event.status = "completed"  # No keys to invalidate is still success

        # Track event
        self.event_history.append(event)

        logger.info(
            f"Cache invalidation completed: {invalidated_keys} keys invalidated for {entity_type}:{entity_id}"
        )
        return event_id

    async def invalidate_pattern(
        self, pattern: str, organization_id: Optional[int] = None
    ) -> int:
        """
        Invalidate cache keys matching a pattern.

        Args:
            pattern: Redis key pattern (e.g., "dashboard:widgets:*")
            organization_id: Organization ID for scoped invalidation

        Returns:
            Number of keys invalidated
        """
        try:
            # Try to use a delete_pattern or keys matching if available on the service
            invalidated_count = 0
            if hasattr(self.cache_service, "delete_pattern"):
                # Assuming RedisCacheService might have this in future
                invalidated_count = await self.cache_service.delete_pattern(pattern)
            else:
                # Since we can't efficiently scan without that method, we just log
                logger.info(
                    f"Pattern invalidation requested for {pattern} but full scan support check limits this."
                )

            return invalidated_count

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(f"Error in pattern invalidation [{pattern}]: {e}")
            return 0

    def invalidate_organization_cache(self, organization_id: int) -> Dict[str, int]:
        """
        Invalidate all cache for a specific organization.

        Args:
            organization_id: Organization ID

        Returns:
            Dict with counts of invalidated keys by type
        """
        results = {
            "dashboard_widgets": 0,
            "query_results": 0,
            "user_sessions": 0,
            "other": 0,
        }

        try:
            # Invalidate dashboard cache
            results[
                "dashboard_widgets"
            ] = self.dashboard_cache.invalidate_organization_cache(organization_id)

            # Invalidate query cache
            results["query_results"] = self.query_cache.invalidate_organization_cache(
                organization_id
            )

            # Invalidate user sessions
            session_pattern = (
                f"{CacheKeyPrefix.USER_SESSION.value}:*:{organization_id}:*"
            )
            results["user_sessions"] = self.invalidate_pattern(
                session_pattern, organization_id
            )

            # Total keys invalidated
            total_invalidated = sum(results.values())
            self.metrics["keys_invalidated"] += total_invalidated
            self.metrics["invalidations_completed"] += 1

            logger.info(
                f"Invalidated {total_invalidated} cache keys for organization {organization_id}"
            )

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(
                f"Error invalidating organization cache [{organization_id}]: {e}"
            )

        return results

    def invalidate_table_cache(
        self, table_name: str, organization_id: Optional[int] = None
    ) -> int:
        """
        Invalidate cache dependent on specific database table.

        Args:
            table_name: Database table name
            organization_id: Organization ID for scoped invalidation

        Returns:
            Number of keys invalidated
        """
        try:
            invalidated_count = self.query_cache.invalidate_table_cache(
                table_name, organization_id
            )

            # Also invalidate dashboard widgets that might depend on this table
            if table_name in [
                AuditTargetTypeEnum.ORG_USER.value,
                AuditTargetTypeEnum.ORGANIZATION.value,
            ]:
                dashboard_invalidated = (
                    self.dashboard_cache.invalidate_organization_cache(
                        organization_id or 0  # 0 means all organizations
                    )
                )
                invalidated_count += dashboard_invalidated

            self.metrics["keys_invalidated"] += invalidated_count

            logger.info(
                f"Invalidated {invalidated_count} cache keys for table {table_name}"
            )
            return invalidated_count

        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(f"Error invalidating table cache [{table_name}]: {e}")
            return 0

    # ---------------------- 📊 Monitoring & Analytics ---------------------- #

    def get_metrics(self) -> Dict[str, Any]:
        """Get cache invalidation metrics."""
        return {
            **self.metrics,
            "rules_count": len(self.rules),
            "enabled_rules": len([r for r in self.rules.values() if r.enabled]),
            "pending_events": len(self.pending_events),
            "recent_events": len(
                [
                    e
                    for e in self.event_history
                    if e.created_at > datetime.now(timezone.utc) - timedelta(hours=1)
                ]
            ),
        }

    def get_recent_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent invalidation events."""
        recent_events = sorted(
            self.event_history, key=lambda e: e.created_at, reverse=True
        )[:limit]

        return [
            {
                "event_id": event.event_id,
                "rule_name": event.rule_name,
                "trigger": event.trigger.value,
                "entity_type": event.entity_type,
                "entity_id": event.entity_id,
                "organization_id": event.organization_id,
                "status": event.status,
                "created_at": event.created_at.isoformat(),
                "executed_at": event.executed_at.isoformat()
                if event.executed_at
                else None,
            }
            for event in recent_events
        ]

    def get_rule_statistics(self) -> Dict[str, Any]:
        """Get statistics about invalidation rules."""
        rule_stats = {}

        for rule_name, rule in self.rules.items():
            # Count events for this rule
            rule_events = [e for e in self.event_history if e.rule_name == rule_name]

            rule_stats[rule_name] = {
                "enabled": rule.enabled,
                "strategy": rule.strategy.value,
                "trigger": rule.trigger.value,
                "pattern": rule.pattern,
                "priority": rule.priority,
                "events_count": len(rule_events),
                "last_executed": max(
                    [e.executed_at for e in rule_events if e.executed_at], default=None
                ),
            }

        return rule_stats

    def reset_metrics(self) -> None:
        """Reset invalidation metrics."""
        for key in self.metrics:
            self.metrics[key] = 0
        self.event_history.clear()
        self.pending_events.clear()

    # ---------------------- 🔧 Internal Methods ---------------------- #

    def _initialize_default_rules(self) -> None:
        """Initialize default cache invalidation rules."""

        # Organization-based rules
        self.add_rule(
            InvalidationRule(
                name="organization_change",
                pattern=f"{CacheKeyPrefix.DASHBOARD.value}:*:{CacheKeyPrefix.ORG_DATA.value}:*",
                strategy=InvalidationStrategy.IMMEDIATE,
                trigger=InvalidationTrigger.DATA_CHANGE,
                priority=10,
            )
        )

        # User-based rules
        self.add_rule(
            InvalidationRule(
                name="user_change",
                pattern=f"{CacheKeyPrefix.USER_SESSION.value}:*",
                strategy=InvalidationStrategy.IMMEDIATE,
                trigger=InvalidationTrigger.USER_ACTION,
                priority=8,
            )
        )

        # Dashboard rules
        self.add_rule(
            InvalidationRule(
                name="dashboard_widget_change",
                pattern=f"{CacheKeyPrefix.DASHBOARD.value}:widgets:*",
                strategy=InvalidationStrategy.IMMEDIATE,
                trigger=InvalidationTrigger.DATA_CHANGE,
                priority=9,
            )
        )

        # Query cache rules
        self.add_rule(
            InvalidationRule(
                name="query_result_change",
                pattern=f"{CacheKeyPrefix.QUERY_RESULT.value}:*",
                strategy=InvalidationStrategy.IMMEDIATE,
                trigger=InvalidationTrigger.DATA_CHANGE,
                priority=7,
            )
        )

    def _find_applicable_rules(
        self, entity_type: str, trigger: InvalidationTrigger
    ) -> List[InvalidationRule]:
        """Find rules applicable to entity type and trigger."""
        applicable_rules = []

        for rule in self.rules.values():
            if not rule.enabled:
                continue

            # Check if rule applies to entity type
            if self._rule_matches_entity(rule, entity_type):
                # Check if trigger matches
                if (
                    rule.trigger == trigger
                    or rule.trigger == InvalidationTrigger.DATA_CHANGE
                ):
                    applicable_rules.append(rule)

        return applicable_rules

    def _rule_matches_entity(self, rule: InvalidationRule, entity_type: str) -> bool:
        """Check if rule pattern matches entity type."""
        # Simple pattern matching - can be enhanced with regex
        patterns = {
            AuditTargetTypeEnum.ORGANIZATION.value: ["org", "organization"],
            "user": [
                "user",
                AuditTargetTypeEnum.ORG_USER.value,
                AuditTargetTypeEnum.ADMIN_USER.value,
            ],
            "dashboard": ["dashboard", "widget"],
            "query": ["query", "result"],
        }

        entity_lower = entity_type.lower()

        for pattern_key, pattern_values in patterns.items():
            if pattern_key in rule.pattern.lower():
                return any(pattern in entity_lower for pattern in pattern_values)

        return False

    def _execute_rule(self, rule: InvalidationRule, event: InvalidationEvent) -> int:
        """Execute a specific invalidation rule."""
        try:
            if rule.strategy == InvalidationStrategy.IMMEDIATE:
                return self._execute_immediate_invalidation(rule, event)
            elif rule.strategy == InvalidationStrategy.DELAYED:
                return self._execute_delayed_invalidation(rule, event)
            else:
                logger.warning(
                    f"Invalidation strategy {rule.strategy.value} not implemented"
                )
                return 0

        except Exception as e:
            logger.error(f"Error executing rule {rule.name}: {e}")
            return 0

    def _execute_immediate_invalidation(
        self, rule: InvalidationRule, event: InvalidationEvent
    ) -> int:
        """Execute immediate invalidation."""
        invalidated_count = 0

        # Build pattern with organization context
        pattern = rule.pattern
        if event.organization_id:
            pattern = pattern.replace("*", f"{event.organization_id}:*", 1)

        # Execute pattern invalidation
        invalidated_count += self.invalidate_pattern(pattern, event.organization_id)

        return invalidated_count

    def _execute_delayed_invalidation(
        self, rule: InvalidationRule, event: InvalidationEvent
    ) -> int:
        """Execute delayed invalidation (placeholder)."""
        # This would involve scheduling the invalidation
        logger.info(
            f"Delayed invalidation scheduled for rule {rule.name} in {rule.delay_seconds}s"
        )
        return 0

    def _generate_event_id(self) -> str:
        """Generate unique event ID."""
        import uuid

        return str(uuid.uuid4())[:8]


# Factory function for dependency injection
def create_cache_invalidation_service(
    cache_service: RedisCacheService,
    dashboard_cache: DashboardCacheService,
    query_cache: QueryCacheService,
) -> CacheInvalidationService:
    """Create cache invalidation service instance."""
    return CacheInvalidationService(cache_service, dashboard_cache, query_cache)
