# Manual Test Queries for Data Masking

Here are 5 `curl` queries to verify that sensitive data is correctly masked in the API responses.

**Prerequisites:**
1.  **Authentication**: You need a valid JWT token for a **regular Admin** user (NOT Superadmin). Superadmins see unmasked data.
    *   If you don't have a regular admin token, create a new admin user via the API (using a superadmin token) and then log in as that new admin.
    *   Replace `YOUR_ADMIN_TOKEN` in the commands below with your actual token.

## 1. List Admin Users
Verifies masking of `email` and `username`.

```bash
curl -X GET "http://localhost:8001/api/v1/admin-users" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json"
```
**Look for:** `email` like `j*******@example.com` and `username` like `j*******`.

## 2. Get Specific Admin User
Verifies masking for a single resource.

```bash
curl -X GET "http://localhost:8001/api/v1/admin-users/1" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json"
```
**Look for:** Masked `email` and `username`.

## 3. List Organization Users
Verifies masking of `email`, `username`, `phone_number`, and `profile_photo_url`.

```bash
curl -X GET "http://localhost:8001/api/v1/org-users" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json"
```
**Look for:** Masked `email`, `phone_number` (e.g., `+1******1234`), and `profile_photo_url`.

## 4. List EHR Integrations
Verifies masking of `metadata` (JSON blob).

```bash
curl -X GET "http://localhost:8001/api/v1/ehr-integrations" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json"
```
**Look for:** `metadata` field where sensitive keys (like `api_key`, `secret`) are masked or the whole blob is generic masked if configured.

## 5. List Audit Logs
Verifies masking of `details`, `old_values`, `new_values` (JSON blobs), and `ip_address`.

```bash
curl -X GET "http://localhost:8001/api/v1/audit-logs" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json"
```
**Look for:** `ip_address` like `192.168.***.***` and masked values inside `details`, `old_values`, or `new_values`.
