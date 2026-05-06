# Admin Users Router Cleanup Plan

## Problem
The admin_users router has redundant `dependencies=[Depends(require_admin)]` on individual routes.

## Current State
- No router-level dependency in `v1/__init__.py`
- 15 per-route dependencies in `admin_users/router.py`
- Redundant authentication checks

## Solution

### Option 1: Router-Level Dependency (RECOMMENDED)

**Pros:**
- Single point of authentication
- Cleaner code
- Better performance
- Follows DRY principle

**Cons:**
- Need to exclude public routes (login, forgot-password, reset-password)

**Implementation:**

1. Split admin_users into two routers:
   - `auth_router` - Public routes (login, logout, password reset)
   - `admin_router` - Protected routes (everything else)

2. Apply `require_admin` only to protected router

```python
# In admin_users/__init__.py
from fastapi import APIRouter

# Public auth routes (no authentication required)
auth_router = APIRouter(prefix="/admin-users/auth", tags=["Admin Auth"])
auth_router.include_router(...)  # login, forgot-password, reset-password

# Protected admin routes (require admin)
admin_router = APIRouter(prefix="/admin-users", tags=["Admin Users"])
admin_router.include_router(...)  # all other routes

# In v1/__init__.py
router.include_router(auth_router)  # No dependencies
router.include_router(admin_router, dependencies=[Depends(require_admin)])
```

### Option 2: Keep Per-Route Dependencies

**Pros:**
- More granular control
- Can have different requirements per route

**Cons:**
- Redundant code
- Harder to maintain
- Performance overhead

**Current routes that need admin:**
- List, Get, Create, Update, Delete
- Activate, Deactivate, Restore
- Change role, Bulk create, etc.

**Current routes that are public:**
- POST /auth/login
- POST /auth/refresh
- POST /auth/forgot-password
- POST /auth/reset-password
- POST /auth/logout (should require auth)

### Option 3: Context-Based Manual Checks (NOT RECOMMENDED)

Remove all dependencies and check manually:

```python
@router.get("/")
async def list_admin_users(request: Request):
    current_user = request.state.current_user
    if not current_user or current_user.role not in [AdminRoleEnum.ADMIN, AdminRoleEnum.SUPERADMIN]:
        raise HTTPException(status_code=403, detail="Forbidden")
    # ... rest of code
```

**Cons:**
- Lots of boilerplate
- Easy to forget checks
- Not recommended

## Recommended Approach

**Split the router into auth and admin sections:**

```python
# app/presentation/v1/admin_users/router.py

# Public auth router (no authentication required)
auth_router = APIRouter(
    prefix="/admin-users/auth",
    tags=["Admin Authentication"],
)

@auth_router.post("/login")
async def login(...):
    ...

@auth_router.post("/refresh")
async def refresh_token(...):
    ...

@auth_router.post("/forgot-password")
async def forgot_password(...):
    ...

@auth_router.post("/reset-password")
async def reset_password(...):
    ...

# Protected admin router (requires admin authentication)
admin_router = APIRouter(
    prefix="/admin-users",
    tags=["Admin Users"],
    dependencies=[Depends(require_admin)],  # Apply once here
)

@admin_router.get("/")
async def list_admin_users(...):
    # No need for dependencies here
    ...

@admin_router.get("/me")
async def get_current_admin(...):
    # No need for dependencies here
    ...

# ... all other protected routes

# Export both routers
__all__ = ["auth_router", "admin_router"]
```

Then in `v1/__init__.py`:
```python
from .admin_users import auth_router as admin_auth_router
from .admin_users import admin_router as admin_users_router

router.include_router(admin_auth_router)  # Public
router.include_router(admin_users_router)  # Protected (has require_admin)
```

## Benefits

✅ **Single authentication point** - Applied once at router level
✅ **Cleaner code** - No repeated dependencies
✅ **Better performance** - Authentication checked once
✅ **Clear separation** - Public vs protected routes
✅ **Easier maintenance** - Change auth in one place
✅ **Follows best practices** - DRY principle

## Action Items

1. [ ] Split router into auth and admin sections
2. [ ] Move public routes to auth_router
3. [ ] Move protected routes to admin_router
4. [ ] Apply require_admin to admin_router only
5. [ ] Remove all per-route dependencies
6. [ ] Update v1/__init__.py to include both routers
7. [ ] Test all endpoints
8. [ ] Apply same pattern to org_users

## Files to Modify

1. `app/presentation/v1/admin_users/router.py` - Split into two routers
2. `app/presentation/v1/admin_users/__init__.py` - Export both routers
3. `app/presentation/v1/__init__.py` - Include both routers

## Estimated Effort

- 30 minutes to split router
- 15 minutes to test
- Total: 45 minutes

This is the cleanest and most maintainable solution!
