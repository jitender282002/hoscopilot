# Legacy API Compatibility Layer

## Overview

This module provides **backward compatibility** for the old framework API endpoints (`origin/old_framework`). It allows existing clients to continue using the old API endpoints while the system runs on the new framework.

 **IMPORTANT**: All endpoints in this module are **DEPRECATED** and will be removed in a future version. Please migrate to the new API endpoints as soon as possible.

## Purpose

- **Zero-downtime migration**: Existing clients can continue working while you migrate them
- **Gradual migration**: Migrate clients one at a time without breaking others
- **Transparent wrapper**: Old endpoints automatically map to new API functionality
- **Deprecation warnings**: All calls are logged to help track migration progress

## Architecture

```
┌─────────────────────┐
│  Legacy Client      │
│  (Old API calls)    │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Legacy Wrapper     │  ← This Module
│  /api/v1/admin/*    │
└──────────┬──────────┘
           │
           │ (Transforms request/response)
           │
           ▼
┌─────────────────────┐
│  New API            │
│  /api/v1/*          │
└─────────────────────┘
```

## Endpoints Provided

### Admin Authentication (`/api/v1/admin/auth/*`)

| Old Endpoint | New Endpoint | Status |
|--------------|--------------|--------|
| `POST /api/v1/admin/auth/login` | `POST /api/v1/admin-users/auth/login` | ✅ Mapped |
| `POST /api/v1/admin/auth/create` | `POST /api/v1/admin-users` | ✅ Mapped |
| `POST /api/v1/admin/auth/change-password` | `POST /api/v1/admin-users/change-password` | ✅ Mapped |
| `POST /api/v1/admin/auth/forgot-password` | `POST /api/v1/password-reset-tokens/forgot-password` | ✅ Mapped |
| `POST /api/v1/admin/auth/reset-password` | `POST /api/v1/password-reset-tokens/reset-password` | ✅ Mapped |
| `GET /api/v1/admin/auth/me` | `GET /api/v1/admin-users/me` | ✅ Mapped |
| `GET /api/v1/admin/auth/users` | `GET /api/v1/admin-users` | ✅ Mapped |
| `DELETE /api/v1/admin/auth/users/{id}` | `DELETE /api/v1/admin-users/{id}` | ✅ Mapped |

### Organizations (`/api/v1/admin/organizations/*`)

| Old Endpoint | New Endpoint | Status |
|--------------|--------------|--------|
| `POST /api/v1/admin/organizations` | `POST /api/v1/organizations` | ✅ Mapped |
| `GET /api/v1/admin/organizations` | `GET /api/v1/organizations` | ✅ Mapped |
| `GET /api/v1/admin/organizations/{id}` | `GET /api/v1/organizations/{id}` | ✅ Mapped |
| `PUT /api/v1/admin/organizations/{id}` | `PUT /api/v1/organizations/{id}` | ✅ Mapped |
| `DELETE /api/v1/admin/organizations/{id}` | `DELETE /api/v1/organizations/{id}` | ✅ Mapped |
| `PUT /api/v1/admin/organizations/{id}/activate` | `POST /api/v1/organizations/{id}/activate` | ✅ Mapped |
| `PUT /api/v1/admin/organizations/{id}/deactivate` | `POST /api/v1/organizations/{id}/deactivate` | ✅ Mapped |
| `POST /api/v1/admin/organizations/{id}/invite-user` | `POST /api/v1/org-users/invite` | ✅ Mapped |
| `GET /api/v1/admin/organizations/users` | `GET /api/v1/org-users` | ✅ Mapped |
| `PUT /api/v1/admin/organizations/users/{id}/activate` | `POST /api/v1/org-users/{id}/activate` | ✅ Mapped |
| `PUT /api/v1/admin/organizations/users/{id}/deactivate` | `POST /api/v1/org-users/{id}/deactivate` | ✅ Mapped |
| `PUT /api/v1/admin/organizations/users/{id}/change-role` | `PATCH /api/v1/admin-users/org-users/{id}/role` | ✅ Mapped |

**Total**: 22 endpoints fully mapped

## How It Works

### Request Transformation

The wrapper automatically transforms old request formats to new formats:

```python
# Old format
{
    "email": "user@example.com",
    "username": "johndoe",
    "password": "secret123"
}

# Automatically transformed to new format
{
    "name": "johndoe",  # Auto-generated from username
    "email": "user@example.com",
    "username": "johndoe",
    "password": "secret123",
    "role": "ADMIN",  # Default value
    "is_active": true  # Default value
}
```

### Response Transformation

Responses are transformed back to the old format:

```python
# New API response
{
    "id": 1,
    "name": "John Doe",
    "email": "user@example.com",
    "username": "johndoe",
    "role": "ADMIN",
    "is_active": true,
    "created_at": "2024-01-01T00:00:00Z",
    # ... more fields
}

# Transformed to legacy format
{
    "success": true,
    "data": {
        "id": 1,
        "email": "user@example.com",
        "username": "johndoe",
        "is_active": true
    },
    "message": "Admin created",
    "http_status": 201
}
```

## Deprecation Warnings

All legacy endpoint calls are logged with warnings:

```
[WARNING] Legacy API called: POST /api/v1/admin/auth/login - 
Please migrate to POST /api/v1/admin-users/auth/login
```

This helps you track which clients are still using the old API.

## Monitoring Migration Progress

### View Deprecation Logs

```bash
# Filter logs for legacy API usage
grep "Legacy API called" logs/app.log

# Count legacy API calls by endpoint
grep "Legacy API called" logs/app.log | cut -d':' -f2 | sort | uniq -c
```

### Swagger UI

All legacy endpoints are marked as **DEPRECATED** in the Swagger UI (`/docs`):
- They appear with a strikethrough
- Tagged as " Legacy API (Deprecated)"
- Include migration instructions in descriptions

## Migration Guide

### Step 1: Identify Legacy API Usage

Check your application logs to see which endpoints are being called:

```bash
grep "Legacy API called" logs/app.log | cut -d':' -f2 | sort | uniq
```

### Step 2: Update Client Code

For each legacy endpoint, update to the new endpoint:

**Example: Login**

```javascript
// OLD
const response = await fetch('/api/v1/admin/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password })
});

// NEW
const response = await fetch('/api/v1/admin-users/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password })
});
// Note: Response now includes refresh_token and user profile
```

### Step 3: Test New Endpoints

Test each migrated endpoint thoroughly before deploying.

### Step 4: Deploy Gradually

Deploy client updates gradually:
1. Deploy to staging
2. Monitor for errors
3. Deploy to production in phases
4. Monitor legacy API usage

### Step 5: Remove Legacy Code

Once all clients are migrated:
1. Verify no legacy API calls in logs for 30 days
2. Remove legacy router from `app/presentation/__init__.py`
3. Delete `app/presentation/legacy/` directory

## Breaking Changes Handled

The wrapper automatically handles these breaking changes:

### 1. Missing Required Fields

**Old**: Admin create didn't require `name`
**New**: Admin create requires `name`
**Solution**: Auto-generates name from username

### 2. Password Confirmation

**Old**: Password endpoints didn't require confirmation
**New**: Password endpoints require `confirm_password`
**Solution**: Auto-fills confirmation with same password

### 3. HTTP Method Changes

**Old**: Activate/deactivate used `PUT`
**New**: Activate/deactivate use `POST`
**Solution**: Wrapper accepts `PUT` and calls `POST`

### 4. Reason Fields

**Old**: Delete/activate/deactivate didn't require reason
**New**: These operations require reason
**Solution**: Auto-fills with default reason

### 5. Endpoint Paths

**Old**: `/api/v1/admin/auth/*` and `/api/v1/admin/organizations/*`
**New**: Multiple new paths
**Solution**: Wrapper maintains old paths

## Configuration

### Enable/Disable Legacy API

To disable the legacy API (after migration is complete):

```python
# In app/presentation/__init__.py

# Comment out this line:
# router.include_router(legacy_router)
```

### Custom Deprecation Warnings

Modify `app/presentation/legacy/admin_auth.py` or `admin_organizations.py` to customize warnings:

```python
logger.warning(
    f"Legacy API called: {endpoint} - "
    f"Please migrate to {new_endpoint} by {deadline}"
)
```

## Testing

### Test Legacy Endpoints

```bash
# Test legacy login
curl -X POST http://localhost:8000/api/v1/admin/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "password"}'

# Should work and return legacy format response
```

### Verify Deprecation Warnings

```bash
# Check logs for warnings
tail -f logs/app.log | grep "Legacy API"
```

## Limitations

### Not Supported

The following old framework features are **NOT** supported:

1. **Session-based authentication** - New API uses JWT only
2. **Old Redis session format** - New API uses different session structure
3. **Old database schema** - Requires migration to new schema

### Partial Support

1. **Response format** - Some fields may be missing or renamed
2. **Error messages** - Error format may differ slightly
3. **Validation rules** - New API has stricter validation

## Security Considerations

### Authentication

- Legacy endpoints use the **same authentication** as new endpoints
- JWT tokens work for both old and new endpoints
- No separate authentication mechanism

### Authorization

- Legacy endpoints use the **new permission system**
- Old role checks are mapped to new permissions
- May be more restrictive than old API

### Audit Logging

- All legacy API calls are logged with:
  - Endpoint called
  - User who called it
  - Timestamp
  - Migration recommendation

## Performance

### Overhead

- **Minimal overhead**: Simple request/response transformation
- **No database queries**: Just DTO conversion
- **Same business logic**: Calls new API directly

### Caching

- Legacy endpoints benefit from new API caching
- No separate cache needed

## Troubleshooting

### Issue: "Field 'name' is required"

**Cause**: Legacy wrapper failed to auto-generate name
**Solution**: Check `admin_auth.py` line ~150

### Issue: "Permission denied"

**Cause**: New API has stricter permissions
**Solution**: Update user roles/permissions

### Issue: "Invalid token"

**Cause**: Token format changed
**Solution**: Re-authenticate to get new token

### Issue: "Endpoint not found"

**Cause**: Legacy router not included
**Solution**: Check `app/presentation/__init__.py`

## Support

For issues or questions:

1. Check `API_MIGRATION_MAPPING.md` for detailed endpoint mapping
2. Check `api_migration_mapping.json` for programmatic mapping
3. Review Swagger UI at `/docs` for endpoint documentation
4. Check application logs for deprecation warnings

## Timeline

| Phase | Timeline | Action |
|-------|----------|--------|
| **Phase 1** | Now | Legacy API available for all clients |
| **Phase 2** | 1-3 months | Gradual client migration |
| **Phase 3** | 3-6 months | Monitor for legacy usage |
| **Phase 4** | 6+ months | Remove legacy API |

## Files

```
app/presentation/legacy/
├── __init__.py              # Main legacy router
├── admin_auth.py            # Admin auth endpoints wrapper
├── admin_organizations.py   # Organizations endpoints wrapper
└── README.md               # This file
```

## Related Documentation

- `API_MIGRATION_MAPPING.md` - Detailed 1:1 endpoint mapping
- `api_migration_mapping.json` - Programmatic mapping data
- `endpoint_comparison.json` - Full endpoint comparison
- `/docs` - Swagger UI with all endpoints
