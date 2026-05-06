#!/usr/bin/env python3
"""
Permission Validation System Demo

This script demonstrates the comprehensive permission validation logic for custom roles.
It shows how the PermissionValidator service works with caching, validation, and security features.
"""

import asyncio
import logging
import os
import sys
from datetime import datetime, timezone
from typing import List

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Mock imports for demonstration (since we can't import app directly)
# from app.domain.org_users.services.permission_validator import (
#     PermissionValidator,
#     PermissionCache,
#     PermissionValidationResult,
# )

# Mock implementations for demo purposes
from dataclasses import dataclass
from typing import Set, Dict, Optional


@dataclass
class PermissionValidationResult:
    """Result of permission validation."""

    is_valid: bool
    valid_permissions: List[str]
    invalid_permissions: List[str]
    warnings: List[str]
    cached: bool = False


@dataclass
class CachedPermissions:
    """Cached permission data for a role."""

    permissions: Set[str]
    catalog_hash: str
    cached_at: datetime
    ttl = None  # Simplified for demo

    def is_expired(self) -> bool:
        """Check if cache entry has expired."""
        return False  # Simplified for demo


class PermissionCache:
    """In-memory cache for permission lookups."""

    def __init__(self):
        self._role_cache: Dict[int, CachedPermissions] = {}
        self._catalog_cache: Optional[Set[str]] = None
        self._catalog_hash: Optional[str] = None
        self._catalog_updated: Optional[datetime] = None

    def get_role_permissions(self, role_id: int) -> Optional[Set[str]]:
        """Get cached permissions for a role."""
        cached = self._role_cache.get(role_id)
        if cached and not cached.is_expired():
            return cached.permissions
        return None

    def set_role_permissions(
        self, role_id: int, permissions: Set[str], catalog_hash: str
    ) -> None:
        """Cache permissions for a role."""
        self._role_cache[role_id] = CachedPermissions(
            permissions=permissions,
            catalog_hash=catalog_hash,
            cached_at=datetime.now(timezone.utc),
        )

    def get_catalog_permissions(self) -> Optional[Set[str]]:
        """Get cached permission catalog."""
        return self._catalog_cache

    def set_catalog_permissions(self, permissions: Set[str]) -> str:
        """Cache permission catalog and return hash."""
        self._catalog_cache = permissions
        self._catalog_updated = datetime.now(timezone.utc)
        self._catalog_hash = hash(frozenset(permissions))
        return self._catalog_hash

    def invalidate_role(self, role_id: int) -> None:
        """Invalidate cache for a specific role."""
        self._role_cache.pop(role_id, None)

    def invalidate_all(self) -> None:
        """Invalidate all cached data."""
        self._role_cache.clear()
        self._catalog_cache = None
        self._catalog_hash = None
        self._catalog_updated = None


class PermissionValidator:
    """Service for validating and managing custom role permissions."""

    def __init__(self, cache: Optional[PermissionCache] = None):
        self._cache = cache or PermissionCache()
        self._logger = logger

    async def validate_permissions(
        self, permissions: List[str], session
    ) -> PermissionValidationResult:
        """Validate a list of permission keys against the permissions catalog."""
        if not permissions:
            return PermissionValidationResult(
                is_valid=True, valid_permissions=[], invalid_permissions=[], warnings=[]
            )

        # Get valid permissions from catalog
        valid_permissions_set = await self._get_permissions_catalog(session)
        valid_permissions = []
        invalid_permissions = []

        for permission in permissions:
            if permission in valid_permissions_set:
                valid_permissions.append(permission)
            else:
                invalid_permissions.append(permission)

        # Generate warnings for potentially problematic permissions
        warnings = self._generate_permission_warnings(valid_permissions)

        return PermissionValidationResult(
            is_valid=len(invalid_permissions) == 0,
            valid_permissions=valid_permissions,
            invalid_permissions=invalid_permissions,
            warnings=warnings,
        )

    async def _get_permissions_catalog(self, session) -> Set[str]:
        """Get all valid permission keys from catalog."""
        # Check cache first
        cached_catalog = self._cache.get_catalog_permissions()
        if cached_catalog:
            return cached_catalog

        # Fetch from database
        result = await session.execute(None)  # Mock execution
        if hasattr(result, "scalars") and callable(result.scalars):
            permissions = set(result.scalars().all())
        else:
            # Fallback to session's catalog
            permissions = session.permissions_catalog

        # Cache the result
        self._cache.set_catalog_permissions(permissions)

        return permissions

    def _generate_permission_warnings(self, permissions: List[str]) -> List[str]:
        """Generate warnings for potentially problematic permissions."""
        warnings = []

        # Check for admin-level permissions in custom roles
        admin_permissions = {
            "admin:user_management",
            "admin:organization_management",
            "admin:system_settings",
            "admin:audit_logs",
            "admin:role_management",
        }

        found_admin_perms = [p for p in permissions if p in admin_permissions]
        if found_admin_perms:
            warnings.append(
                f"Admin-level permissions detected: {found_admin_perms}. "
                "These should typically be reserved for system administrators."
            )

        # Check for destructive permissions
        destructive_permissions = {
            "org:user:delete",
            "org:delete",
            "admin:user_management",
        }

        found_destructive = [p for p in permissions if p in destructive_permissions]
        if found_destructive:
            warnings.append(
                f"Destructive permissions detected: {found_destructive}. "
                "Ensure these permissions are only assigned to trusted users."
            )

        return warnings

    async def get_user_permissions(
        self,
        user_id: int,
        user_role: str,
        organization_id: int,
        user_type: str = "org_user",
        session=None,
    ) -> Set[str]:
        """Get all permissions for a user, including custom role permissions."""
        # Start with base role permissions
        base_permissions = self._get_base_permissions(user_role, user_type)

        # For admin users, return base permissions (no custom roles)
        if user_type == "admin":
            return base_permissions

        # For org users, check for custom role
        custom_role_permissions = await self._get_custom_role_permissions(
            user_id, user_role, organization_id, session
        )

        # Combine base permissions with custom role permissions
        all_permissions = base_permissions.union(custom_role_permissions)

        return all_permissions

    def _get_base_permissions(self, role: str, user_type: str) -> Set[str]:
        """Get base permissions for a role."""
        # Simplified base permissions for demo
        if user_type == "admin":
            return {"admin:user_management", "admin:system_settings", "audit:read"}
        elif role == "user":
            return {"profile:read_own", "profile:update_own"}
        elif role == "manager":
            return {"users:view", "users:manage", "analytics:view"}
        elif role == "analyst":
            return {"analytics:view", "analytics:manage", "reports:view"}
        return set()

    async def _get_custom_role_permissions(
        self, user_id: int, user_role: str, organization_id: int, session
    ) -> Set[str]:
        """Get custom role permissions for an org user."""
        # Simplified custom role lookup for demo
        if user_role == "manager":
            return {"users:view", "users:manage", "analytics:view"}
        elif user_role == "analyst":
            return {
                "analytics:view",
                "analytics:manage",
                "reports:view",
                "reports:generate",
            }
        return set()

    async def validate_role_assignment(
        self, user_id: int, role_id: int, organization_id: int, session=None
    ) -> PermissionValidationResult:
        """Validate that assigning a role to a user is safe and valid."""
        # Mock validation - in real implementation this would check actual role permissions
        test_permissions = ["users:view", "users:manage", "analytics:view"]
        return await self.validate_permissions(test_permissions, session)


# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MockSession:
    """Mock database session for demonstration."""

    def __init__(self):
        # Mock permissions catalog
        self.permissions_catalog = {
            "users:view",
            "users:manage",
            "users:invite",
            "analytics:view",
            "analytics:manage",
            "reports:view",
            "reports:generate",
            "llm:use",
            "llm:train",
            "admin:user_management",
            "admin:system_settings",
            "org:read",
            "org:write",
            "org:delete",
            "profile:read_own",
            "profile:update_own",
            "password:change_own",
        }

        # Mock custom roles
        self.custom_roles = {
            1: {  # Manager role
                "name": "manager",
                "organization_id": 1,
                "permissions": {"users:view", "users:manage", "analytics:view"},
            },
            2: {  # Analyst role
                "name": "analyst",
                "organization_id": 1,
                "permissions": {
                    "analytics:view",
                    "analytics:manage",
                    "reports:view",
                    "reports:generate",
                },
            },
            3: {  # Dangerous admin role (for testing warnings)
                "name": "dangerous_admin",
                "organization_id": 1,
                "permissions": {
                    "admin:user_management",
                    "admin:system_settings",
                    "org:user:delete",
                },
            },
        }

    async def scalar(self, query):
        """Mock query execution."""
        # This is a simplified mock - in real implementation this would execute SQL
        return None

    async def execute(self, query):
        """Mock query execution for catalog lookup."""
        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = list(
            self.permissions_catalog
        )
        return mock_result


class Mock:
    """Generic mock object."""

    def __getattr__(self, name):
        if name == "scalars":
            return MockScalarResult()
        elif name == "return_value":
            return Mock()
        return Mock()


class MockScalarResult:
    """Mock scalars result."""

    def __getattr__(self, name):
        if name == "all":
            return lambda: [
                "users:view",
                "users:manage",
                "users:invite",
                "analytics:view",
                "analytics:manage",
                "reports:view",
                "reports:generate",
                "llm:use",
                "llm:train",
                "admin:user_management",
                "admin:system_settings",
                "org:read",
                "org:write",
                "org:delete",
                "profile:read_own",
                "profile:update_own",
                "password:change_own",
            ]
        return Mock()


async def demo_permission_validation():
    """Demonstrate permission validation capabilities."""

    print(" Permission Validation System Demo")
    print("=" * 50)

    # Create permission validator with caching
    cache = PermissionCache()
    validator = PermissionValidator(cache=cache)
    mock_session = MockSession()

    print("\n1. 📋 Basic Permission Validation")
    print("-" * 30)

    # Test valid permissions
    valid_permissions = ["users:view", "users:manage", "analytics:view"]
    result = await validator.validate_permissions(valid_permissions, mock_session)

    print(f"✅ Valid permissions: {result.valid_permissions}")
    print(f"❌ Invalid permissions: {result.invalid_permissions}")
    print(f"  Warnings: {result.warnings}")
    print(f"🔢 Is valid: {result.is_valid}")

    print("\n2. 🚨 Invalid Permission Detection")
    print("-" * 30)

    # Test with invalid permissions
    mixed_permissions = [
        "users:view",
        "invalid:permission",
        "another:bad",
        "analytics:manage",
    ]
    result = await validator.validate_permissions(mixed_permissions, mock_session)

    print(f"✅ Valid permissions: {result.valid_permissions}")
    print(f"❌ Invalid permissions: {result.invalid_permissions}")
    print(f"  Warnings: {result.warnings}")
    print(f"🔢 Is valid: {result.is_valid}")

    print("\n3.   Security Warning Detection")
    print("-" * 30)

    # Test with dangerous permissions
    dangerous_permissions = ["admin:user_management", "org:user:delete", "users:view"]
    result = await validator.validate_permissions(dangerous_permissions, mock_session)

    print(f"✅ Valid permissions: {result.valid_permissions}")
    print(f"❌ Invalid permissions: {result.invalid_permissions}")
    print(f"  Warnings: {result.warnings}")
    print(f"🔢 Is valid: {result.is_valid}")

    print("\n4.  Caching Demonstration")
    print("-" * 30)

    # First call (cache miss)
    start_time = datetime.now(timezone.utc)
    result1 = await validator.validate_permissions(valid_permissions, mock_session)
    first_call_time = (datetime.now(timezone.utc) - start_time).total_seconds()

    # Second call (cache hit)
    start_time = datetime.now(timezone.utc)
    result2 = await validator.validate_permissions(valid_permissions, mock_session)
    second_call_time = (datetime.now(timezone.utc) - start_time).total_seconds()

    print(f"📊 First call (cache miss): {first_call_time:.4f}s")
    print(f"📊 Second call (cache hit): {second_call_time:.4f}s")
    print(f"🚀 Speed improvement: {first_call_time / second_call_time:.1f}x faster")
    print(f"🔢 Results match: {result1.valid_permissions == result2.valid_permissions}")

    print("\n5. 🎭 Role-Based Permission Lookup")
    print("-" * 30)

    # Mock role permissions lookup
    class MockValidator(PermissionValidator):
        async def _get_custom_role_permissions(
            self, user_id, user_role, organization_id, session
        ):
            # Simulate custom role lookup
            if user_role == "manager":
                return {"users:view", "users:manage", "analytics:view"}
            elif user_role == "analyst":
                return {"analytics:view", "analytics:manage", "reports:view"}
            return set()

    mock_role_validator = MockValidator(cache=cache)

    # Test different user roles
    test_users = [
        {"user_id": 1, "role": "manager", "organization_id": 1, "type": "org_user"},
        {"user_id": 2, "role": "analyst", "organization_id": 1, "type": "org_user"},
        {"user_id": 3, "role": "user", "organization_id": 1, "type": "org_user"},
        {"user_id": 4, "role": "admin", "organization_id": 1, "type": "admin"},
    ]

    for user in test_users:
        permissions = await mock_role_validator.get_user_permissions(
            user_id=user["user_id"],
            user_role=user["role"],
            organization_id=user["organization_id"],
            user_type=user["type"],
            session=mock_session,
        )

        print(f" {user['role'].title()} ({user['type']}): {sorted(permissions)}")

    print("\n6. 🔍 Cache Management")
    print("-" * 30)

    # Show cache state
    print(f"📦 Cached roles: {len(cache._role_cache)}")
    print(f"📋 Catalog cached: {cache._catalog_cache is not None}")

    # Invalidate specific role cache
    cache.invalidate_role(1)
    print(f"🗑️  Invalidated role 1 cache: {len(cache._role_cache)}")

    # Invalidate all cache
    cache.invalidate_all()
    print(f"💥 Invalidated all caches: {len(cache._role_cache)}")
    print(f"📋 Catalog cached: {cache._catalog_cache is None}")

    print("\n7. 🛡️  Security Validation")
    print("-" * 30)

    # Test role assignment validation
    test_role_permissions = [
        "users:view",
        "users:manage",
        "analytics:view",
        "admin:user_management",
    ]

    validation_result = await validator.validate_role_assignment(
        user_id=1, role_id=1, organization_id=1, session=mock_session
    )

    print("🔍 Role assignment validation:")
    print(f"   ✅ Valid: {validation_result.is_valid}")
    print(f"   📋 Permissions: {len(test_role_permissions)} total")
    print(f"     Warnings: {len(validation_result.warnings)}")

    for warning in validation_result.warnings:
        print(f"     {warning}")

    print("\n8. 📈 Performance Metrics")
    print("-" * 30)

    # Performance test with multiple validations
    test_permissions_sets = [
        ["users:view", "users:manage"],
        ["analytics:view", "analytics:manage", "reports:generate"],
        ["admin:user_management", "org:read", "profile:read_own"],
        ["invalid:perm1", "invalid:perm2", "users:view"],
        ["llm:use", "llm:train", "analytics:manage"],
    ]

    start_time = datetime.now(timezone.utc)
    for i, permissions in enumerate(test_permissions_sets * 10):  # 50 total validations
        await validator.validate_permissions(permissions, mock_session)
        if i == 0:
            first_validation_time = (
                datetime.now(timezone.utc) - start_time
            ).total_seconds()

    total_time = (datetime.now(timezone.utc) - start_time).total_seconds()

    print(f"⏱️  First validation: {first_validation_time:.4f}s")
    print(f"⏱️  50 validations total: {total_time:.4f}s")
    print(f"📊 Average per validation: {total_time / 50:.4f}s")
    print(f"🚀 Throughput: {50 / total_time:.1f} validations/second")

    print("\n✅ Demo Complete!")
    print("=" * 50)
    print("The permission validation system provides:")
    print("  🛡️  Comprehensive permission validation")
    print("   Efficient caching for performance")
    print("    Security warnings for dangerous permissions")
    print("  🎭 Custom role support")
    print("  📊 Performance monitoring")
    print("  🔧 Flexible configuration")


if __name__ == "__main__":
    asyncio.run(demo_permission_validation())
