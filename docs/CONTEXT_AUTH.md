# Context-Based Authentication & RBAC

This document explains the new middleware-based authentication and RBAC system.

## Overview

The new system uses middleware to extract and validate JWT tokens once per request, making the current user available throughout the application via:
1. **Request State**: `request.state.current_user`
2. **Context Variables**: `current_user_context.get()`
3. **Dependency Injection**: `Depends(get_current_user_from_request)`

## Architecture

### Middleware Stack (in order)

1. **LoggingMiddleware** - Logs all requests
2. **TracingMiddleware** - Distributed tracing
3. **AuthContextMiddleware** - Extracts & validates JWT tokens
4. **RBACMiddleware** - Monitors role-based access
5. **SecurityHeadersMiddleware** - Security headers
6. **CORSMiddleware** - CORS handling

### Components

#### 1. AuthContextMiddleware (`app/core/middleware/auth_context.py`)

**Purpose**: Extract and validate JWT tokens, populate request state

**What it does**:
- Extracts `Authorization: Bearer <token>` header
- Validates and decodes JWT token
- Creates `CurrentUser` object from token payload
- Stores user in `request.state.current_user`
- Sets user in `current_user_context` ContextVar
- Does NOT enforce authentication (that's done by route dependencies)

**Benefits**:
- Token validated once per request (not per route)
- User available everywhere via context
- No database calls in middleware
- Gracefully handles missing/invalid tokens

#### 2. RBACMiddleware (`app/core/middleware/rbac.py`)

**Purpose**: Monitor and log role-based access patterns

**What it does**:
- Logs access attempts with user role information
- Monitors public vs protected paths
- Provides `RoleChecker` dependency for route-level enforcement

**Benefits**:
- Centralized access logging
- Easy to audit who accessed what
- Flexible role enforcement

#### 3. Context Dependencies (`app/core/auth/context_dependencies.py`)

**Purpose**: Provide FastAPI dependencies that use middleware-populated context

**Functions**:
- `get_current_user_from_request(request)` - Get user from request state (can be None)
- `require_authenticated_user(request)` - Require user (raises 401 if not authenticated)
- `get_optional_current_user(request)` - Get user or None (for optional auth)

## Usage Patterns

### Pattern 1: Public Endpoint (No Auth)

```python
@router.get("/public")
async def public_endpoint():
    """No authentication required."""
    return {"message": "Public"}
```

### Pattern 2: Optional Authentication

```python
from app.core.auth import get_optional_current_user

@router.get("/optional")
async def optional_endpoint(
    current_user=Depends(get_optional_current_user)
):
    """Works differently for authenticated vs unauthenticated users."""
    if current_user:
        return {"message": f"Hello, {current_user.username}!"}
    else:
        return {"message": "Hello, anonymous!"}
```

### Pattern 3: Require Authentication (Any Role)

```python
from app.core.auth import require_authenticated_user

@router.get("/authenticated")
async def authenticated_endpoint(
    current_user=Depends(require_authenticated_user)
):
    """Requires authentication but no specific role."""
    return {
        "user_id": current_user.id,
        "role": current_user.role,
    }
```

### Pattern 4: Require Specific Role (Router Level)

```python
from app.core.auth import require_admin

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],  # All routes require admin
)

@router.get("/users")
async def list_users(request: Request):
    """Admin-only endpoint."""
    # User is already validated as admin by router dependency
    current_user = get_current_user_from_request(request)
    return {"admin_id": current_user.id}
```

### Pattern 5: Access User in Services/Use Cases

```python
from app.core.middleware import get_current_user_from_context

class MyService:
    def do_something(self):
        """Access current user from anywhere in the application."""
        current_user = get_current_user_from_context()
        
        if current_user:
            logger.info(f"Action by user {current_user.id}")
            # Use current_user for audit logging, etc.
        
        # ... rest of logic
```

### Pattern 6: Direct Request State Access

```python
@router.get("/direct")
async def direct_access(request: Request):
    """Most efficient - direct access to request state."""
    current_user = request.state.current_user
    
    if current_user:
        return {"user_id": current_user.id}
    else:
        return {"message": "Not authenticated"}
```

## Migration Guide

### Before (Old Pattern)

```python
from app.core.auth import get_current_admin_entity

@router.get("/items")
async def list_items(
    current_admin=Depends(get_current_admin_entity)  # ❌ Fetches from DB
):
    return {"admin_id": current_admin.id}
```

**Problems**:
- Database call on every request
- Token validated twice (router + route)
- Redundant with router-level dependencies

### After (New Pattern)

```python
from app.core.auth import get_current_user_from_request

@router.get("/items")
async def list_items(request: Request):
    """User already validated by router-level dependency."""
    current_user = get_current_user_from_request(request)  # ✅ From request state
    return {"user_id": current_user.id}
```

**Benefits**:
- No database call
- Token validated once by middleware
- Cleaner code

## Performance Comparison

### Old Approach
```
Request → Route Dependency (validate token) → 
Route Dependency (fetch from DB) → 
Handler → 
Use Case (validate token again?) → 
Response
```
**Cost**: 2-3 token validations + 1 DB call per request

### New Approach
```
Request → Middleware (validate token once) → 
Route Dependency (check request.state) → 
Handler → 
Use Case (get from context) → 
Response
```
**Cost**: 1 token validation + 0 DB calls per request

## Context Variable Benefits

### 1. Accessible Everywhere

```python
# In a repository
class AuditRepository:
    def log_action(self, action: str):
        current_user = get_current_user_from_context()
        if current_user:
            # Automatic audit logging with user context
            self.create_log(user_id=current_user.id, action=action)
```

### 2. No Dependency Injection Needed

```python
# In a utility function
def send_notification(message: str):
    current_user = get_current_user_from_context()
    if current_user:
        # Personalize notification
        message = f"{current_user.username}: {message}"
    # Send notification
```

### 3. Background Tasks

```python
@router.post("/process")
async def process_data(background_tasks: BackgroundTasks):
    current_user = get_current_user_from_context()
    
    # User context preserved in background task
    background_tasks.add_task(
        process_in_background,
        user_id=current_user.id if current_user else None
    )
```

## Security Considerations

### 1. Middleware Order Matters

AuthContextMiddleware must run BEFORE route handlers but AFTER logging/tracing.

### 2. Token Validation

- Tokens are validated once by middleware
- Invalid tokens are logged but don't fail the request
- Route dependencies enforce authentication requirements

### 3. Context Cleanup

- Context variables are cleared after each request
- No risk of context leaking between requests

### 4. Public Paths

RBACMiddleware has built-in public path handling:
```python
public_paths = {"/", "/health", "/docs", "/redoc", "/openapi.json"}
public_path_prefixes = ["/api/v1/admin-users/auth/", "/api/v1/auth/"]
```

## Best Practices

### 1. Use Router-Level Dependencies for Role Requirements

```python
# ✅ Good - Apply once to entire router
router = APIRouter(
    prefix="/admin",
    dependencies=[Depends(require_admin)],
)
```

```python
# ❌ Bad - Repeat on every route
@router.get("/users", dependencies=[Depends(require_admin)])
@router.get("/roles", dependencies=[Depends(require_admin)])
@router.get("/logs", dependencies=[Depends(require_admin)])
```

### 2. Access User from Request State in Handlers

```python
# ✅ Good - Direct access
@router.get("/items")
async def list_items(request: Request):
    current_user = request.state.current_user
```

```python
# ❌ Bad - Unnecessary dependency
@router.get("/items")
async def list_items(current_user=Depends(get_current_user_from_request)):
    # current_user already in request.state
```

### 3. Use Context in Services/Use Cases

```python
# ✅ Good - Access from context
class MyUseCase:
    async def execute(self):
        current_user = get_current_user_from_context()
        # Use current_user
```

```python
# ❌ Bad - Pass as parameter everywhere
class MyUseCase:
    async def execute(self, current_user: CurrentUser):
        # Have to pass current_user through entire call chain
```

### 4. Optional Auth for Public Endpoints

```python
# ✅ Good - Gracefully handle both cases
@router.get("/items")
async def list_items(current_user=Depends(get_optional_current_user)):
    if current_user:
        # Show personalized items
        return get_user_items(current_user.id)
    else:
        # Show public items
        return get_public_items()
```

## Troubleshooting

### Issue: current_user is None

**Cause**: Token not provided or invalid

**Solution**: Check Authorization header format: `Bearer <token>`

### Issue: Context variable is None in use case

**Cause**: Context not set or cleared

**Solution**: Ensure AuthContextMiddleware is registered and running

### Issue: 401 Unauthorized on protected route

**Cause**: Route requires authentication but token not provided

**Solution**: Provide valid JWT token in Authorization header

## Summary

The new context-based authentication system provides:

✅ **Better Performance** - Token validated once, no redundant DB calls
✅ **Cleaner Code** - Less boilerplate, no repeated dependencies  
✅ **More Flexible** - Access user anywhere via context
✅ **Better Logging** - Centralized access monitoring
✅ **Easier Testing** - Mock context variables instead of dependencies
✅ **Type Safe** - Full type hints throughout

This is a significant improvement over the old per-route dependency approach!
