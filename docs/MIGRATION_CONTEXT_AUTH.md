# Migration to Context-Based Authentication - Pattern Guide

## The Pattern

With the new middleware-based authentication, follow this pattern in all route handlers:

### Before (Old Pattern - DON'T USE)
```python
@router.get("/items")
async def list_items(
    current_user=Depends(get_current_user),  # ❌ Remove this
):
    return {"user_id": current_user.id}
```

### After (New Pattern - USE THIS)
```python
@router.get("/items")
async def list_items(request: Request):
    # Get current user from request state (populated by AuthContextMiddleware)
    current_user = request.state.current_user
    
    # current_user will be None if not authenticated
    # current_user will be CurrentUser object if authenticated
    
    return {"user_id": current_user.id if current_user else None}
```

## Step-by-Step Migration

### 1. Remove Dependency Parameter
```python
# Before
async def my_route(
    current_user=Depends(get_current_user),  # ❌ Remove this line
):

# After  
async def my_route(request: Request):  # ✅ Just need Request
```

### 2. Add Current User Assignment
```python
async def my_route(request: Request):
    # Add this at the start of the function
    current_user = request.state.current_user
    
    # Rest of your code...
```

### 3. Handle None Case
```python
# current_user might be None if not authenticated
# Always check before accessing properties

# ❌ Bad - will crash if not authenticated
user_id = current_user.id

# ✅ Good - safe access
user_id = current_user.id if current_user else None

# ✅ Good - explicit check
if current_user:
    user_id = current_user.id
else:
    user_id = None
```

## Router-Level Authentication

If your router requires authentication for ALL routes, use router-level dependency:

```python
router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],  # ✅ All routes require admin
)

@router.get("/users")
async def list_users(request: Request):
    # User is guaranteed to be authenticated and admin
    current_user = request.state.current_user
    # current_user will never be None here
    return {"admin_id": current_user.id}
```

## Complete Example

```python
from fastapi import APIRouter, Request, Query
from typing import Optional

router = APIRouter(
    prefix="/items",
    tags=["Items"],
    dependencies=[Depends(require_admin)],  # Require admin for all routes
)

@router.get("/")
async def list_items(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    request: Request = None,
):
    """List items with pagination."""
    # Get current user from request state
    current_user = request.state.current_user
    
    # Since router requires admin, current_user is guaranteed to exist
    logger.info(
        "Listing items",
        extra={
            "user_id": current_user.id,
            "page": page,
            "limit": limit,
        }
    )
    
    # Use current_user in business logic
    items = await get_items(user_id=current_user.id, page=page, limit=limit)
    
    return {
        "items": items,
        "user": {
            "id": current_user.id,
            "username": current_user.username,
            "role": current_user.role,
        }
    }
```

## Files to Update

The following files need to be updated:

1. `app/presentation/v1/escalation_rules/router.py` - ✅ STARTED
2. `app/presentation/v1/ai_agent_logs/router.py` - ⏳ TODO
3. `app/presentation/v1/ehr_integrations/job_runs/router.py` - ⏳ TODO  
4. `app/presentation/v1/admin_users/router.py` - ⏳ TODO

## Checklist for Each Function

- [ ] Remove `current_user=Depends(get_current_user)` from function signature
- [ ] Ensure `request: Request` parameter exists
- [ ] Add `current_user = request.state.current_user` at start of function
- [ ] Update all `current_admin` references to `current_user`
- [ ] Add None checks where appropriate (`current_user.id if current_user else None`)
- [ ] Remove `get_current_user` from imports

## Benefits

✅ **Performance**: Token validated once by middleware, not per route
✅ **Simplicity**: No dependency injection boilerplate
✅ **Consistency**: Same pattern everywhere
✅ **Type Safety**: CurrentUser type is preserved
✅ **Flexibility**: Easy to check if user is authenticated or not
