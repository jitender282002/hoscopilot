# Error Handling Best Practices & Standards

## Overview
This document outlines the error handling strategy for the Acuron API, ensuring consistency, clarity, and adherence to industry standards.

## Core Principles

### 1. **Exception Hierarchy**
```
Exception (Python built-in)
└── HTTPException (FastAPI)
    └── AppException (Custom base)
        ├── BadRequestException (400)
        ├── UnauthorizedException (401)
        ├── ForbiddenException (403)
        ├── NotFoundException (404)
        ├── ConflictException (409)
        └── Domain-specific exceptions
            ├── OrgUserNotFoundError
            ├── OrganizationNotFoundError
            └── etc.
```

### 2. **Global Exception Handlers**
Located in `app/core/exception_handlers.py`:
- `app_exception_handler`: Handles all `AppException` instances
- `http_exception_handler`: Handles FastAPI `HTTPException`
- `validation_exception_handler`: Handles Pydantic validation errors
- `unhandled_exception_handler`: Catches unexpected exceptions

### 3. **Exception Flow**
```
Endpoint → Use Case → Domain Logic
    ↓           ↓            ↓
Catch specific exceptions only
    ↓
Let others bubble up to global handlers
```

## Best Practices

### ✅ DO: Catch Specific Exceptions

```python
@router.post("/users")
async def create_user(payload: CreateUserDTO):
    try:
        user = await use_case.execute(payload)
        return user
    except OrgUserAlreadyExistsError as e:
        # Re-raise domain exceptions directly
        raise e
    except ValueError as e:
        # Convert Python exceptions to HTTP exceptions
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
```

### ✅ DO: Use Domain Exceptions

```python
# In domain layer
if not user:
    raise OrgUserNotFoundError(user_id=user_id)

# In presentation layer - just let it bubble up!
user = await get_user_use_case.execute(user_id)
```

### ✅ DO: Provide Structured Error Details

```python
class OrgUserNotFoundError(AppException):
    def __init__(self, user_id: Optional[int] = None):
        detail = f"Org user with ID {user_id} not found"
        super().__init__(
            status_code=404,
            detail=detail,
            code="ORG_USER_NOT_FOUND",
            meta={"user_id": user_id}
        )
```

### ❌ DON'T: Catch and Re-wrap Exceptions

```python
# BAD - Double serialization
try:
    user = await use_case.execute(user_id)
except OrgUserNotFoundError as e:
    raise HTTPException(
        status_code=404,
        detail=str(e)  # ❌ Stringifies the dict detail!
    )

# GOOD - Let it bubble up
user = await use_case.execute(user_id)
```

### ❌ DON'T: Use Generic Exception Handlers

```python
# BAD - Hides real errors
try:
    user = await use_case.execute(user_id)
except Exception as e:
    if isinstance(e, HTTPException):
        raise e  # ❌ Wasteful check
    raise HTTPException(status_code=500, detail=str(e))

# GOOD - Be specific or let it bubble
try:
    user = await use_case.execute(user_id)
except ValueError as e:
    raise HTTPException(status_code=400, detail=str(e))
# All other exceptions bubble up to global handler
```

### ❌ DON'T: Mask Status Codes

```python
# BAD - 404 becomes 500
try:
    user = await use_case.execute(user_id)
except Exception as e:  # ❌ Catches 404 errors too!
    raise HTTPException(status_code=500, detail="Failed")

# GOOD - Preserve status codes
user = await use_case.execute(user_id)
# OrgUserNotFoundError (404) bubbles up correctly
```

## Error Response Format

### Standard Response
```json
{
  "detail": "Org user with ID 123 not found",
  "code": "ORG_USER_NOT_FOUND",
  "meta": {
    "user_id": 123,
    "request_id": "abc-123"
  }
}
```

### Validation Error Response
```json
{
  "detail": "Invalid request data. Please check the provided information.",
  "code": "VALIDATION_ERROR",
  "meta": {
    "error_count": 2,
    "errors": [
      {
        "loc": ["body", "email"],
        "msg": "value is not a valid email address",
        "type": "value_error.email"
      }
    ]
  }
}
```

## Exception Handling by Layer

### Presentation Layer (Routers)
**Responsibility**: Convert domain exceptions to HTTP responses
- Catch specific domain exceptions if custom handling needed
- Let most exceptions bubble up to global handlers
- Never catch generic `Exception` unless absolutely necessary

### Application Layer (Use Cases)
**Responsibility**: Orchestrate business logic
- Raise domain exceptions for business rule violations
- Let infrastructure exceptions bubble up
- Don't catch exceptions unless recovering

### Domain Layer (Entities, Services)
**Responsibility**: Enforce business rules
- Raise domain-specific exceptions
- Never catch exceptions
- Keep exceptions pure (no HTTP concepts)

### Infrastructure Layer (Repositories)
**Responsibility**: Data access
- Raise domain exceptions for not found, conflicts
- Convert DB exceptions to domain exceptions
- Log infrastructure errors

## Security Considerations

### 1. **Don't Leak Sensitive Information**
```python
# BAD
except Exception as e:
    raise HTTPException(status_code=500, detail=str(e))  # ❌ May leak DB details

# GOOD
except Exception as e:
    logger.error(f"Failed to create user: {e}", exc_info=True)
    raise HTTPException(status_code=500, detail="Failed to create user")
```

### 2. **Use Generic Messages for Security Endpoints**
```python
# Password reset - don't reveal if email exists
try:
    await send_reset_email(email)
except UserNotFoundError:
    pass  # Silent fail for security
return {"message": "If account exists, reset link sent"}
```

### 3. **Rate Limit Error Messages**
```python
# Prevent enumeration attacks
if failed_attempts > 5:
    raise TooManyRequestsException(
        detail="Too many attempts. Try again later.",
        headers={"Retry-After": "300"}
    )
```

## Testing Error Handling

### Unit Tests
```python
def test_user_not_found_raises_404():
    with pytest.raises(OrgUserNotFoundError) as exc_info:
        use_case.execute(user_id=999)
    assert exc_info.value.status_code == 404
    assert "999" in exc_info.value.detail
```

### Integration Tests
```python
def test_create_duplicate_user_returns_409(client):
    # Create user
    client.post("/users", json=user_data)
    # Attempt duplicate
    response = client.post("/users", json=user_data)
    assert response.status_code == 409
    assert response.json()["code"] == "ORG_USER_ALREADY_EXISTS"
```

## Monitoring & Logging

### Log Levels
- `ERROR`: Unexpected exceptions (500 errors)
- `WARNING`: Expected exceptions (400, 404, 409 errors)
- `INFO`: Successful operations
- `DEBUG`: Detailed flow information

### Structured Logging
```python
logger.error(
    "Failed to create user",
    exc_info=True,
    extra={
        "user_id": user_id,
        "organization_id": org_id,
        "error_code": exc.code,
    }
)
```

## Migration Checklist

When refactoring error handling:
- [ ] Remove generic `except Exception` blocks
- [ ] Remove `isinstance(e, HTTPException)` checks
- [ ] Let domain exceptions bubble up
- [ ] Use specific exception types
- [ ] Add proper logging
- [ ] Update tests
- [ ] Document new exceptions

## Common Patterns

### Pattern 1: Simple CRUD
```python
@router.get("/{user_id}")
async def get_user(user_id: int):
    # No try-except needed!
    user = await use_case.execute(user_id)
    return user
```

### Pattern 2: With Validation
```python
@router.post("/")
async def create_user(payload: CreateUserDTO):
    try:
        user = await use_case.execute(payload)
        return user
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
```

### Pattern 3: Multiple Specific Exceptions
```python
@router.put("/{user_id}")
async def update_user(user_id: int, payload: UpdateUserDTO):
    try:
        user = await use_case.execute(user_id, payload)
        return user
    except OrgUserNotFoundError as e:
        raise e  # Bubbles up as 404
    except OrgUserAlreadyExistsError as e:
        raise e  # Bubbles up as 409
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
```

## References

- FastAPI Exception Handling: https://fastapi.tiangolo.com/tutorial/handling-errors/
- HTTP Status Codes: https://httpstatuses.com/
- Python Exception Best Practices: https://docs.python.org/3/tutorial/errors.html
