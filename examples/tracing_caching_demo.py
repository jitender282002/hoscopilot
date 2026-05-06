"""
Distributed Tracing and Advanced Caching Demo
This file demonstrates how to use the new tracing and caching features
in a real-world scenario.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Dict, List, Optional

from app.core.config import Settings
from app.core.tracing import TracingService
from app.core.tracing.decorators import (
    trace_async_function,
    trace_database_operation,
    trace_external_service_call
)
from app.infrastructure.cache.decorators import (
    cached,
    cached_query,
    cached_user_data,
    cached_organization_data,
    invalidate_cache,
    cache_warm,
    CacheManager
)
from app.infrastructure.cache.multi_level_cache import CacheStrategy, MultiLevelCache


@dataclass
class User:
    """Sample user model."""
    id: int
    name: str
    email: str
    organization_id: int


@dataclass
class Organization:
    """Sample organization model."""
    id: int
    name: str
    settings: Dict[str, any]


class UserService:
    """Example service demonstrating tracing and caching usage."""

    def __init__(self, cache_service: MultiLevelCache, tracing_service: TracingService):
        self.cache_service = cache_service
        self.tracing_service = tracing_service
        self.cache_manager = CacheManager(cache_service)

    @trace_async_function(
        name="user.get_by_id",
        include_args=True,
        include_result=True
    )
    @cached_user_data(
        cache_service=None,  # Will be injected
        ttl_hours=2,
        data_type="profile"
    )
    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """
        Get user by ID with tracing and caching.

        This method demonstrates:
        - Async function tracing with arguments and results
        - User data caching with automatic key generation
        - TTL-based cache invalidation
        """
        # Simulate database query
        await asyncio.sleep(0.1)  # Simulate DB latency

        # Add tracing event
        self.tracing_service.add_span_event(
            "database_query_executed",
            {"table": "users", "user_id": user_id}
        )

        # Mock user data
        if user_id > 0:
            return User(
                id=user_id,
                name=f"User {user_id}",
                email=f"user{user_id}@example.com",
                organization_id=1
            )
        return None

    @trace_async_function(
        name="user.get_organization_users",
        attributes={"operation": "list_users"}
    )
    @cached(
        cache_service=None,
        ttl_seconds=600,
        strategy=CacheStrategy.WRITE_BEHIND,
        key_prefix="org_users"
    )
    async def get_organization_users(self, organization_id: int) -> List[User]:
        """
        Get all users for an organization.

        Demonstrates:
        - Organization-specific caching
        - Write-beind strategy for better performance
        - Custom cache key prefix
        """
        # Simulate expensive query
        await asyncio.sleep(0.2)

        # Mock data
        users = [
            User(id=1, name="User 1", email="user1@example.com", organization_id=organization_id),
            User(id=2, name="User 2", email="user2@example.com", organization_id=organization_id),
        ]

        # Add custom tracing attribute
        self.tracing_service.set_span_attribute("user_count", len(users))

        return users

    @trace_database_operation(operation_type="select")
    @cached_query(
        cache_service=None,
        ttl_minutes=30,
        table_name="users"
    )
    async def search_users(self, filters: Dict[str, any]) -> List[User]:
        """
        Search users with database tracing and query caching.

        Demonstrates:
        - Database operation tracing
        - Query result caching with hash-based keys
        - Table-specific cache invalidation
        """
        await asyncio.sleep(0.15)

        # Mock search results
        results = [
            User(id=1, name="User 1", email="user1@example.com", organization_id=1),
        ]

        # Add tracing baggage for context
        self.tracing_service.add_baggage("search_filters", str(filters))

        return results

    @trace_async_function(name="user.create")
    @invalidate_cache(
        cache_service=None,
        pattern="user:*",
        keys=["user:count"]
    )
    async def create_user(self, user_data: Dict[str, any]) -> User:
        """
        Create a new user with cache invalidation.

        Demonstrates:
        - Function tracing
        - Automatic cache invalidation on writes
        - Pattern-based invalidation
        """
        await asyncio.sleep(0.1)

        # Create user
        new_user = User(
            id=int(time.time()),
            name=user_data["name"],
            email=user_data["email"],
            organization_id=user_data["organization_id"]
        )

        # Add tracing event
        self.tracing_service.add_span_event(
            "user_created",
            {"user_id": new_user.id, "organization_id": new_user.organization_id}
        )

        return new_user

    @trace_external_service_call(
        service_name="email_service",
        endpoint="https://api.emailservice.com/send"
    )
    async def send_welcome_email(self, user: User) -> bool:
        """
        Send welcome email via external service.

        Demonstrates:
        - External service call tracing
        - Network operation monitoring
        - Error handling and tracing
        """
        await asyncio.sleep(0.5)  # Simulate network latency

        # Simulate email sending
        success = True

        # Add tracing attributes
        self.tracing_service.set_span_attribute("email_sent", success)
        self.tracing_service.set_span_attribute("recipient", user.email)

        return success

    @trace_async_function(name="user.update_preferences")
    @cached_user_data(
        cache_service=None,
        ttl_hours=24,
        data_type="preferences"
    )
    async def update_user_preferences(self, user_id: int, preferences: Dict[str, any]) -> bool:
        """
        Update user preferences with caching.

        Demonstrates:
        - User preference caching
        - Long TTL for stable data
        - Function tracing with custom name
        """
        await asyncio.sleep(0.05)

        # Update preferences (mock)
        success = True

        # Add tracing event
        self.tracing_service.add_span_event(
            "preferences_updated",
            {"user_id": user_id, "preference_count": len(preferences)}
        )

        return success


class OrganizationService:
    """Example organization service with advanced caching."""

    def __init__(self, cache_service: MultiLevelCache, tracing_service: TracingService):
        self.cache_service = cache_service
        self.tracing_service = tracing_service
        self.cache_manager = CacheManager(cache_service)

    @trace_async_function(name="organization.get_settings")
    @cached_organization_data(
        cache_service=None,
        ttl_hours=4,
        data_type="settings"
    )
    async def get_organization_settings(self, organization_id: int) -> Dict[str, any]:
        """
        Get organization settings with caching.

        Demonstrates:
        - Organization data caching
        - Extended TTL for configuration data
        - Structured data caching
        """
        await asyncio.sleep(0.1)

        # Mock settings
        settings = {
            "theme": "dark",
            "timezone": "UTC",
            "notifications": True,
            "features": ["analytics", "reporting"]
        }

        return settings

    @cache_warm(
        cache_service=None,
        ttl_seconds=3600
    )
    async def warm_organization_cache(self, organization_id: int) -> None:
        """
        Warm cache for organization data.

        Demonstrates:
        - Cache warming decorator
        - Background cache population
        - Performance optimization
        """
        # This would typically load data from database
        await self.get_organization_settings(organization_id)


# Demo functions

async def demo_tracing_and_caching():
    """Demonstrate tracing and caching features."""

    # Setup (in real app, these would be injected)
    settings = Settings()
    tracing_service = TracingService(settings)
    tracing_service.initialize()

    # Mock Redis client for demo
    class MockRedis:
        async def get(self, key): return None

        async def set(self, key, value, ex=None): return True

        async def delete(self, key): return True

        async def flushdb(self): return True

    cache_service = MultiLevelCache(settings, MockRedis())
    await cache_service.initialize()

    # Create services
    user_service = UserService(cache_service, tracing_service)
    org_service = OrganizationService(cache_service, tracing_service)

    print("🚀 Starting tracing and caching demo...\n")

    # Demo 1: Basic user lookup with caching
    print("📊 Demo 1: User lookup with caching")
    start_time = time.time()

    # First call - cache miss
    user = await user_service.get_user_by_id(1)
    first_call_time = time.time() - start_time
    print(f"First call (cache miss): {first_call_time:.3f}s - User: {user.name if user else 'None'}")

    # Second call - cache hit
    start_time = time.time()
    user = await user_service.get_user_by_id(1)
    second_call_time = time.time() - start_time
    print(f"Second call (cache hit): {second_call_time:.3f}s - User: {user.name if user else 'None'}")
    print(f"Speedup: {first_call_time / second_call_time:.1f}x\n")

    # Demo 2: Organization users with write-behind caching
    print(" Demo 2: Organization users with write-behind caching")
    users = await user_service.get_organization_users(1)
    print(f"Organization users: {len(users)} users retrieved")

    # Demo 3: Database operation tracing
    print("🔍 Demo 3: Database operation tracing")
    search_results = await user_service.search_users({"name": "User"})
    print(f"Search results: {len(search_results)} users found")

    # Demo 4: Cache invalidation
    print("🗑️ Demo 4: Cache invalidation")
    new_user = await user_service.create_user({
        "name": "New User",
        "email": "newuser@example.com",
        "organization_id": 1
    })
    print(f"Created user: {new_user.name} (ID: {new_user.id})")

    # Demo 5: External service call tracing
    print("📧 Demo 5: External service call tracing")
    email_sent = await user_service.send_welcome_email(new_user)
    print(f"Welcome email sent: {email_sent}")

    # Demo 6: Organization settings caching
    print("⚙️ Demo 6: Organization settings caching")
    settings = await org_service.get_organization_settings(1)
    print(f"Organization settings: {len(settings)} settings retrieved")

    # Demo 7: Cache metrics
    print("📈 Demo 7: Cache performance metrics")
    cache_metrics = cache_service.get_metrics()
    print(f"L1 hit rate: {cache_metrics['l1_metrics']['metrics']['hit_rate']:.1f}%")
    print(f"Overall hit rate: {cache_metrics['overall_metrics']['overall_hit_rate']:.1f}%")
    print(f"Total requests: {cache_metrics['overall_metrics']['total_requests']}")

    # Demo 8: Tracing information
    print("\n🔍 Demo 8: Tracing information")
    trace_id = tracing_service.get_trace_id()
    span_id = tracing_service.get_span_id()
    print(f"Current trace ID: {trace_id}")
    print(f"Current span ID: {span_id}")

    # Demo 9: Cache warming
    print("🔥 Demo 9: Cache warming")
    await org_service.warm_organization_cache(2)
    print("Organization cache warmed")

    # Demo 10: Cache management
    print("🛠️ Demo 10: Cache management")
    invalidated = await cache_manager.invalidate_user_cache(1)
    print(f"Invalidated {invalidated} cache entries for user 1")

    print("\n✅ Demo completed successfully!")

    # Cleanup
    await cache_service.shutdown()
    tracing_service.shutdown()


if __name__ == "__main__":
    asyncio.run(demo_tracing_and_caching())
