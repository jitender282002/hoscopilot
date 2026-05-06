# Context-Based Auth Migration Guide

## Overview

This guide shows how to migrate from dependency-based auth to context-based auth with manual checks.

## Pattern

### Before (Dependency-Based)
```python
@router.get("/items", dependencies=[Depends(require_admin)])
async def list_items(
    use_case=Depends(list_items_use_case),
):
    return await use_case.execute()
```

### After (Context-Based with Manual Checks)
```python
@router.get("/items")
async def list_items(
    request: Request,
    use_case=Depends(list_items_use_case),
):
    # Manual auth check at start of function
    from app.core.auth.context_auth_helpers import require_admin_role
    current_user = require_admin_role(request)
    
    return await use_case.execute()
```

## Helper Functions

Located in `app/core/auth/context_auth_helpers.py`:

### 1. `require_authenticated(request)`
- Requires user to be authenticated
- Returns: CurrentUser
- Raises: 401 if not authenticated

### 2. `require_admin_role(request)`
- Requires ADMIN or SUPERADMIN role
- Returns: CurrentUser
- Raises: 401 if not authenticated, 403 if not admin

### 3. `require_superadmin_role(request)`
- Requires SUPERADMIN role only
- Returns: CurrentUser
- Raises: 401 if not authenticated, 403 if not superadmin

### 4. `require_roles(request, allowed_roles)`
- Requires one of the specified roles
- Returns: CurrentUser
- Raises: 401 if not authenticated, 403 if role not allowed

### 5. `require_permission(request, permission)`
- Requires specific permission
- Returns: CurrentUser
- Raises: 401 if not authenticated, 403 if permission not granted

### 6. `check_self_action_prevention(request, target_user_id, action)`
- Prevents self-actions (delete self, deactivate self, etc.)
- Raises: 403 if user is acting on themselves

### 7. `get_current_user_or_none(request)`
- Gets current user or None
- For optional authentication

## Migration Steps

### Step 1: Add Request Parameter

```python
# Before
async def my_route(
    use_case=Depends(...),
):

# After
async def my_route(
    request: Request,  # Add this
    use_case=Depends(...),
):
```

### Step 2: Remove Dependency

```python
# Before
@router.get("/items", dependencies=[Depends(require_admin)])

# After
@router.get("/items")  # Remove dependencies
```

### Step 3: Add Manual Check

```python
async def my_route(request: Request, ...):
    # Add at start of function
    from app.core.auth.context_auth_helpers import require_admin_role
    current_user = require_admin_role(request)
    
    # Rest of function...
```

## Examples by Route Type

### Public Route (No Auth)

```python
@router.post("/auth/login")
async def login(payload: LoginDTO):
    # No auth check needed
    return await use_case.execute(payload)
```

### Authenticated Route (Any User)

```python
@router.get("/me")
async def get_profile(request: Request):
    from app.core.auth.context_auth_helpers import require_authenticated
    current_user = require_authenticated(request)
    
    return {"user_id": current_user.id}
```

### Admin-Only Route

```python
@router.get("/users")
async def list_users(request: Request):
    from app.core.auth.context_auth_helpers import require_admin_role
    current_user = require_admin_role(request)
    
    return await use_case.execute()
```

### Superadmin-Only Route

```python
@router.delete("/{id}/permanent")
async def permanent_delete(request: Request, id: int):
    from app.core.auth.context_auth_helpers import require_superadmin_role
    current_user = require_superadmin_role(request)
    
    return await use_case.execute(id)
```

### Route with Self-Action Prevention

```python
@router.delete("/{user_id}")
async def delete_user(request: Request, user_id: int):
    from app.core.auth.context_auth_helpers import (
        require_admin_role,
        check_self_action_prevention,
    )
    
    current_user = require_admin_role(request)
    check_self_action_prevention(request, user_id, "delete")
    
    return await use_case.execute(user_id)
```

### Route with Permission Check

```python
@router.patch("/{id}/role")
async def change_role(request: Request, id: int):
    from app.core.auth.context_auth_helpers import require_permission
    from app.core.permissions import Permission
    
    current_user = require_permission(request, Permission.ADMIN_ROLE_MANAGEMENT)
    
    return await use_case.execute(id)
```

## Benefits

✅ **No Redundant Token Validation**
- Middleware validates once
- Manual checks just verify role/permissions

✅ **More Flexible**
- Custom error messages
- Complex authorization logic
- Multiple checks in one route

✅ **Better Performance**
- No dependency injection overhead
- Direct access to request.state

✅ **Clearer Code**
- Explicit authorization checks
- Easy to see what's required

✅ **Easier Testing**
- Mock request.state.current_user
- No need to mock dependencies

## Migration Checklist

For each route in `admin_users/router.py`:

- [ ] Line 151: `list_admin_users` - ✅ DONE
- [ ] Line 503: `get_admin_by_id`
- [ ] Line 520: `update_admin_user` (PUT)
- [ ] Line 526: `update_admin_user` (PATCH)
- [ ] Line 590: `change_role`
- [ ] Line 614: `activate_user`
- [ ] Line 657: `restore_user`
- [ ] Line 699: `deactivate_user`
- [ ] Line 742: `delete_admin_user`
- [ ] Line 787: `permanent_delete_user`
- [ ] Line 837: `get_org_user_role`
- [ ] Line 870: `set_org_user_role`
- [ ] Line 908: `bulk_create_users`
- [ ] Line 953: `revoke_sessions`
- [ ] Line 975: `generate_reset_link`

## Automated Migration Script

```python
# Script to help migrate routes
import re

def migrate_route(route_code: str) -> str:
    """Migrate a single route to context-based auth."""
    
    # Remove dependencies parameter
    route_code = re.sub(
        r',?\s*dependencies=\[Depends\(require_\w+\)\]',
        '',
        route_code
    )
    
    # Add Request parameter if not present
    if 'request: Request' not in route_code:
        route_code = route_code.replace(
            'async def ',
            'async def XXX(request: Request, '
        )
    
    # Add auth check at start of function
    # (This needs to be done manually based on route requirements)
    
    return route_code
```

## Next Steps

1. ✅ Created helper functions
2. ✅ Migrated first route (list_admin_users)
3. ⏳ Migrate remaining 14 routes
4. ⏳ Test all endpoints
5. ⏳ Apply same pattern to org_users

Would you like me to:
1. Migrate all routes automatically?
2. Show you a few more examples?
3. Create a script to do bulk migration?
