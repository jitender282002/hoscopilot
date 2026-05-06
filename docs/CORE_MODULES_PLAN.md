# Core Modules Implementation Plan

## Overview

This document outlines the implementation status and plan for the three core modules:
1. **Admin Users** - Platform administrators
2. **Organizations** - Tenant organizations
3. **Org Users** - Organization members/users

## Current Status Analysis

### ✅ Admin Users Module (`app/presentation/v1/admin_users/`)

**Existing Endpoints:**

#### Authentication & Profile
- ✅ `POST /auth/login` - Admin login
- ✅ `POST /auth/refresh` - Refresh access token
- ✅ `POST /change-password` - Change password
- ✅ `GET /me` - Get current admin profile
- ✅ `PUT /me` - Update current admin profile
- ✅ `PATCH /me` - Update current admin profile

#### CRUD Operations
- ✅ `POST /` - Create admin user
- ✅ `GET /` - List admin users (with pagination & filters)
- ✅ `GET /{admin_id}` - Get admin by ID
- ✅ `PUT /{admin_id}` - Update admin user
- ✅ `PATCH /{admin_id}` - Update admin user
- ✅ `DELETE /{admin_id}` - Soft delete admin user

#### User Management
- ✅ `PATCH /{admin_id}/change-role` - Change admin role
- ✅ `PATCH /{admin_id}/activate` - Activate admin user
- ✅ `PATCH /{admin_id}/deactivate` - Deactivate admin user
- ✅ `PATCH /{admin_id}/restore` - Restore soft-deleted admin
- ✅ `DELETE /{admin_id}/permanent` - Permanently delete admin

#### Advanced Features
- ✅ `POST /bulk-create` - Bulk create admin users
- ✅ `POST /revoke-sessions` - Revoke all sessions
- ✅ `POST /generate-reset-link` - Generate password reset link
- ✅ `GET /org-users/{user_id}/role` - Get org user role
- ✅ `PATCH /org-users/{user_id}/role` - Set org user role

**Missing Endpoints:**
- ❌ `POST /forgot-password` - Request password reset
- ❌ `POST /reset-password` - Reset password with token
- ❌ `POST /logout` - Logout (invalidate token)

**Status:** 🟢 **90% Complete** - Core CRUD done, missing password reset flow

---

### ✅ Organizations Module (`app/presentation/v1/organizations/`)

**Existing Endpoints:**

#### CRUD Operations
- ✅ `POST /` - Create organization
- ✅ `GET /` - List organizations (with pagination)
- ✅ `GET /search` - Search organizations
- ✅ `GET /me` - Get current organization
- ✅ `GET /{org_id}` - Get organization by ID
- ✅ `PUT /{org_id}` - Update organization
- ✅ `DELETE /{org_id}` - Soft delete organization

#### Organization Management
- ✅ `PATCH /{org_id}/restore` - Restore soft-deleted org
- ✅ `PATCH /{org_id}/activate` - Activate organization
- ✅ `PATCH /{org_id}/deactivate` - Deactivate organization

**Missing Endpoints:**
- ❌ `GET /{org_id}/stats` - Organization statistics
- ❌ `GET /{org_id}/users` - List organization users
- ❌ `POST /{org_id}/settings` - Update organization settings

**Status:** 🟢 **95% Complete** - Core CRUD done, optional features missing

---

### ✅ Org Users Module (`app/presentation/v1/org_users/`)

**Existing Endpoints:**

#### Authentication & Profile
- ✅ `POST /auth/login` - Org user login
- ✅ `POST /auth/logout` - Org user logout
- ✅ `POST /change-password` - Change password
- ✅ `POST /request-password-reset` - Request password reset
- ✅ `POST /reset-password` - Reset password with token
- ✅ `GET /me` - Get current org user profile
- ✅ `PUT /me` - Update current org user profile

#### CRUD Operations
- ✅ `POST /` - Create org user
- ✅ `GET /` - List org users (with pagination & filters)
- ✅ `GET /{user_id}` - Get org user by ID
- ✅ `PUT /{user_id}` - Update org user
- ✅ `DELETE /{user_id}` - Soft delete org user

#### User Management
- ✅ `PATCH /{user_id}/restore` - Restore soft-deleted user
- ✅ `PATCH /{user_id}/activate` - Activate org user
- ✅ `PATCH /{user_id}/deactivate` - Deactivate org user

#### Invitations
- ✅ `GET /invitations` - List invitations
- ✅ `POST /invitations` - Create invitation
- ✅ `GET /invitations/{token}/verify` - Verify invitation
- ✅ `POST /invitations/{token}/accept` - Accept invitation
- ✅ `POST /invitations/{user_id}/reinvite` - Resend invitation

**Missing Endpoints:**
- ❌ None - All core features implemented!

**Status:** 🟢 **100% Complete** - Fully implemented!

---

## Implementation Priority

### Phase 1: Complete Admin Users (HIGH PRIORITY)

**Tasks:**
1. ✅ Review existing endpoints
2. ⏳ Add missing password reset endpoints
3. ⏳ Add logout endpoint
4. ⏳ Connect to context-based auth
5. ⏳ Test all endpoints

**Missing Endpoints to Add:**

```python
# 1. Forgot Password
@router.post("/forgot-password")
async def forgot_password(
    email: str,
    request: Request,
):
    """Request password reset email."""
    # Generate reset token
    # Send email with reset link
    # Return success message

# 2. Reset Password
@router.post("/reset-password")
async def reset_password(
    token: str,
    new_password: str,
    request: Request,
):
    """Reset password using token."""
    # Validate token
    # Update password
    # Invalidate token
    # Return success message

# 3. Logout
@router.post("/logout")
async def logout(request: Request):
    """Logout current admin user."""
    current_user = request.state.current_user
    # Invalidate current token/session
    # Return success message
```

### Phase 2: Enhance Organizations (MEDIUM PRIORITY)

**Tasks:**
1. ✅ Review existing endpoints
2. ⏳ Add organization statistics endpoint
3. ⏳ Add organization users list endpoint
4. ⏳ Add organization settings endpoint
5. ⏳ Connect to context-based auth
6. ⏳ Test all endpoints

**Optional Endpoints to Add:**

```python
# 1. Organization Statistics
@router.get("/{org_id}/stats")
async def get_organization_stats(
    org_id: int,
    request: Request,
):
    """Get organization statistics."""
    # Return user count, active users, etc.

# 2. Organization Users
@router.get("/{org_id}/users")
async def list_organization_users(
    org_id: int,
    page: int = 1,
    limit: int = 20,
    request: Request,
):
    """List users in organization."""
    # Return paginated user list

# 3. Organization Settings
@router.put("/{org_id}/settings")
async def update_organization_settings(
    org_id: int,
    settings: dict,
    request: Request,
):
    """Update organization settings."""
    # Update settings
    # Return updated settings
```

### Phase 3: Validate Org Users (LOW PRIORITY)

**Tasks:**
1. ✅ Review existing endpoints - COMPLETE
2. ⏳ Connect to context-based auth
3. ⏳ Test all endpoints
4. ⏳ Verify invitation flow works

---

## Context-Based Auth Migration

All three modules need to be updated to use the new context-based authentication:

### Pattern to Apply

**Before:**
```python
async def my_endpoint(
    current_admin=Depends(get_current_admin_entity),  # ❌ Remove
):
    return {"admin_id": current_admin.id}
```

**After:**
```python
async def my_endpoint(request: Request):
    current_user = request.state.current_user  # ✅ Add
    return {"user_id": current_user.id if current_user else None}
```

### Files to Update

1. **Admin Users**
   - `app/presentation/v1/admin_users/router.py` (~20 functions)
   - `app/presentation/v1/admin_users/dependencies.py`

2. **Organizations**
   - `app/presentation/v1/organizations/router.py` (~10 functions)
   - `app/presentation/v1/organizations/dependencies.py`

3. **Org Users**
   - `app/presentation/v1/org_users/router.py` (~20 functions)
   - `app/presentation/v1/org_users/dependencies.py`

---

## Testing Checklist

### Admin Users
- [ ] Create admin user
- [ ] List admin users
- [ ] Get admin by ID
- [ ] Update admin user
- [ ] Delete admin user
- [ ] Login
- [ ] Logout
- [ ] Change password
- [ ] Forgot password
- [ ] Reset password
- [ ] Activate/Deactivate
- [ ] Change role
- [ ] Bulk create

### Organizations
- [ ] Create organization
- [ ] List organizations
- [ ] Get organization by ID
- [ ] Update organization
- [ ] Delete organization
- [ ] Activate/Deactivate
- [ ] Search organizations
- [ ] Get current organization

### Org Users
- [ ] Create org user
- [ ] List org users
- [ ] Get org user by ID
- [ ] Update org user
- [ ] Delete org user
- [ ] Login
- [ ] Logout
- [ ] Change password
- [ ] Request password reset
- [ ] Reset password
- [ ] Activate/Deactivate
- [ ] Invitations (create, verify, accept)

---

## API Documentation

### Admin Users Endpoints

```
POST   /api/v1/admin-users                    - Create admin user
GET    /api/v1/admin-users                    - List admin users
GET    /api/v1/admin-users/me                 - Get current admin
PUT    /api/v1/admin-users/me                 - Update current admin
POST   /api/v1/admin-users/auth/login         - Login
POST   /api/v1/admin-users/auth/refresh       - Refresh token
POST   /api/v1/admin-users/auth/logout        - Logout (NEW)
POST   /api/v1/admin-users/forgot-password    - Forgot password (NEW)
POST   /api/v1/admin-users/reset-password     - Reset password (NEW)
POST   /api/v1/admin-users/change-password    - Change password
GET    /api/v1/admin-users/{id}               - Get admin by ID
PUT    /api/v1/admin-users/{id}               - Update admin
DELETE /api/v1/admin-users/{id}               - Delete admin
PATCH  /api/v1/admin-users/{id}/activate      - Activate admin
PATCH  /api/v1/admin-users/{id}/deactivate    - Deactivate admin
PATCH  /api/v1/admin-users/{id}/change-role   - Change role
PATCH  /api/v1/admin-users/{id}/restore       - Restore admin
POST   /api/v1/admin-users/bulk-create        - Bulk create
```

### Organizations Endpoints

```
POST   /api/v1/organizations                  - Create organization
GET    /api/v1/organizations                  - List organizations
GET    /api/v1/organizations/me               - Get current org
GET    /api/v1/organizations/search           - Search organizations
GET    /api/v1/organizations/{id}             - Get organization
PUT    /api/v1/organizations/{id}             - Update organization
DELETE /api/v1/organizations/{id}             - Delete organization
PATCH  /api/v1/organizations/{id}/activate    - Activate org
PATCH  /api/v1/organizations/{id}/deactivate  - Deactivate org
PATCH  /api/v1/organizations/{id}/restore     - Restore org
GET    /api/v1/organizations/{id}/stats       - Get stats (NEW)
GET    /api/v1/organizations/{id}/users       - List users (NEW)
```

### Org Users Endpoints

```
POST   /api/v1/org-users                      - Create org user
GET    /api/v1/org-users                      - List org users
GET    /api/v1/org-users/me                   - Get current user
PUT    /api/v1/org-users/me                   - Update current user
POST   /api/v1/org-users/auth/login           - Login
POST   /api/v1/org-users/auth/logout          - Logout
POST   /api/v1/org-users/change-password      - Change password
POST   /api/v1/org-users/request-password-reset - Request reset
POST   /api/v1/org-users/reset-password       - Reset password
GET    /api/v1/org-users/{id}                 - Get user by ID
PUT    /api/v1/org-users/{id}                 - Update user
DELETE /api/v1/org-users/{id}                 - Delete user
PATCH  /api/v1/org-users/{id}/activate        - Activate user
PATCH  /api/v1/org-users/{id}/deactivate      - Deactivate user
PATCH  /api/v1/org-users/{id}/restore         - Restore user
GET    /api/v1/org-users/invitations          - List invitations
POST   /api/v1/org-users/invitations          - Create invitation
GET    /api/v1/org-users/invitations/{token}/verify - Verify
POST   /api/v1/org-users/invitations/{token}/accept - Accept
```

---

## Summary

### Current Status
- 🟢 **Admin Users**: 90% complete (missing password reset flow)
- 🟢 **Organizations**: 95% complete (core features done)
- 🟢 **Org Users**: 100% complete (fully implemented)

### Next Steps
1. Add missing admin password reset endpoints
2. Migrate all three modules to context-based auth
3. Test all endpoints thoroughly
4. Add optional organization enhancement endpoints

### Estimated Effort
- **Admin Users**: 2-3 hours (add 3 endpoints + migration)
- **Organizations**: 1-2 hours (migration + optional features)
- **Org Users**: 1 hour (migration only)
- **Total**: 4-6 hours

The foundation is solid - most endpoints already exist and just need to be connected to the new context-based authentication system!
