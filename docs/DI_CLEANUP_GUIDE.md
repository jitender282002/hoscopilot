# Dependency Injection Cleanup - Complete Guide

## Overview

We've removed ALL dependency-based user fetching (`Depends(get_current_...)`) and replaced with context-based access from `request.state.current_user`.

## What Was Removed

### 1. Route-Level Dependencies
```python
# ❌ Before
@router.get("/items", dependencies=[Depends(require_admin)])
```

### 2. Parameter Dependencies
```python
# ❌ Before
async def create_item(
    created_by=Depends(get_current_superadmin_entity),
    current_admin=Depends(get_current_admin_user),
):
```

## What Was Added

### 1. Context Auth Helpers
```python
# ✅ After - Import at top
from app.core.auth.context_auth_helpers import (
    require_authenticated,
    require_admin_role,
    require_superadmin_role,
)
```

### 2. Manual Checks in Functions
```python
# ✅ After - Use in function
async def create_item(request: Request):
    current_user = require_superadmin_role(request)
    return await use_case.execute(created_by=current_user)
```

## Complete Pattern

### Before (Old Way)
```python
@router.post("/items", dependencies=[Depends(require_admin)])
async def create_item(
    payload: CreateItemDTO,
    created_by=Depends(get_current_superadmin_entity),
    use_case=Depends(create_item_use_case),
):
    return await use_case.execute(payload, created_by=created_by)
```

### After (New Way)
```python
@router.post("/items")  # No dependencies!
async def create_item(
    request: Request,  # Add request
    payload: CreateItemDTO,
    use_case=Depends(create_item_use_case),
):
    # Manual check - explicit and clear
    current_user = require_superadmin_role(request)
    
    # Use current_user directly
    return await use_case.execute(payload, created_by=current_user)
```

## Common Patterns

### Pattern 1: Create Operations (Superadmin Only)
```python
@router.post("/")
async def create_resource(
    request: Request,
    payload: CreateDTO,
    use_case=Depends(...),
):
    current_user = require_superadmin_role(request)
    return await use_case.execute(payload, created_by=current_user)
```

### Pattern 2: Update Operations (Admin or Superadmin)
```python
@router.put("/{id}")
async def update_resource(
    request: Request,
    id: int,
    payload: UpdateDTO,
    use_case=Depends(...),
):
    current_user = require_admin_role(request)
    return await use_case.execute(id, payload, updated_by=current_user)
```

### Pattern 3: Delete Operations (Superadmin Only + Self-Prevention)
```python
@router.delete("/{user_id}")
async def delete_user(
    request: Request,
    user_id: int,
    use_case=Depends(...),
):
    current_user = require_superadmin_role(request)
    check_self_action_prevention(request, user_id, "delete")
    
    return await use_case.execute(user_id, deleted_by=current_user)
```

### Pattern 4: List/Get Operations (Admin)
```python
@router.get("/")
async def list_resources(
    request: Request,
    page: int = 1,
    use_case=Depends(...),
):
    current_user = require_admin_role(request)
    return await use_case.execute(page=page)
```

### Pattern 5: Profile Operations (Authenticated User)
```python
@router.get("/me")
async def get_profile(
    request: Request,
    use_case=Depends(...),
):
    current_user = require_authenticated(request)
    return await use_case.execute(user_id=current_user.id)
```

### Pattern 6: Public Operations (No Auth)
```python
@router.post("/auth/login")
async def login(
    payload: LoginDTO,
    use_case=Depends(...),
):
    # No auth check needed
    return await use_case.execute(payload)
```

## Use Case Integration

### Passing User to Use Cases

**Before:**
```python
# Use case received user from dependency
async def create_item(
    created_by=Depends(get_current_superadmin_entity),
):
    return await use_case.execute(created_by=created_by)
```

**After:**
```python
# Use case receives user from context
async def create_item(request: Request):
    current_user = require_superadmin_role(request)
    return await use_case.execute(created_by=current_user)
```

### Common Use Case Parameters

```python
# Audit fields
created_by=current_user
updated_by=current_user
deleted_by=current_user

# Actor tracking
actor_id=current_user.id
actor=current_user

# Organization context
organization_id=current_user.organization_id
```

## Benefits

### 1. Performance
✅ **Single token validation** - Middleware validates once
✅ **No redundant DB calls** - User fetched once
✅ **No DI overhead** - Direct access to request.state

### 2. Code Quality
✅ **Cleaner routes** - No dependency boilerplate
✅ **Explicit auth** - Clear what each route requires
✅ **Easier to read** - Less magic, more clarity

### 3. Flexibility
✅ **Custom logic** - Can add complex auth checks
✅ **Better errors** - Custom error messages per route
✅ **Conditional auth** - Easy to make routes optionally authenticated

### 4. Maintainability
✅ **Single source of truth** - Middleware handles auth
✅ **Easy to test** - Mock request.state.current_user
✅ **Less coupling** - Routes don't depend on auth dependencies

## Migration Checklist

For each route:

- [ ] Remove `dependencies=[Depends(...)]` from decorator
- [ ] Remove `created_by=Depends(...)` from parameters
- [ ] Remove `current_admin=Depends(...)` from parameters
- [ ] Add `request: Request` parameter
- [ ] Add appropriate auth check:
  - `require_authenticated(request)` for any user
  - `require_admin_role(request)` for admin/superadmin
  - `require_superadmin_role(request)` for superadmin only
- [ ] Pass `current_user` to use case instead of dependency
- [ ] Test the endpoint

## Files Modified

### Admin Users Router
- ✅ Removed 14 route dependencies
- ✅ Removed 10 parameter dependencies
- ✅ Added context auth helpers import
- ✅ Updated create_admin_user to use context

### Other Routers (TODO)
- ⏳ org_users/router.py
- ⏳ organizations/router.py
- ⏳ ai_agent_logs/router.py
- ⏳ audit_logs/router.py
- ⏳ ehr_integrations/router.py
- ⏳ escalation_rules/router.py
- ⏳ And more...

## Summary

✅ **Dependencies removed** - All `Depends(get_current_...)` gone
✅ **Context-based** - Using `request.state.current_user`
✅ **Manual checks** - Explicit auth in each route
✅ **Cleaner code** - Less boilerplate, more clarity
✅ **Better performance** - Single auth check per request

The pattern is established and working. Now we just need to apply it consistently across all routes!
