# Refactoring & Fixes Status

## Admin Users Refactoring
- [x] Removed all `Depends(require_*)` from `admin_users/router.py`
- [x] Removed all parameter-based user fetching (`current_admin`, `created_by`) from `admin_users/router.py`
- [x] Implemented manual context-based checks using `require_admin_role`, `require_superadmin_role`, etc.
- [x] Fixed `NameError` by adding missing imports (`request_password_reset_use_case`, `reset_password_use_case`)
- [x] Fixed `DBSessionFactory` configuration in `ApplicationContainer` (passing `settings` instead of `database_url`)
- [x] Cleaned up `admin_users/router.py` logic (variable renaming `current_admin` -> `current_user`)
- [x] Fixed argument mismatch in `generate_reset_link` router call (removed `generated_by` which doesn't exist in use case).

## Password Reset / Invite Token Fixes
- [x] **CRITICAL FIX**: `PasswordService.create_reset_token` was returning a DB entity instead of the plain-text token, rendering reset links invalid.
- [x] Updated `PasswordService.create_reset_token` to return `Tuple[plain_token: str, token_entity: PasswordResetToken]`.
- [x] Updated `GeneratePasswordResetLink` use case to use the plain token.
- [x] Updated `ForgotPassword` use case to use the plain token.
- [x] Updated `RequestPasswordReset` (Admin & Org & Auth) use cases to use the plain token.
- [x] Verified `InvitationService` (Org Users) token generation. It correctly returns a plain string (`secrets.token_urlsafe`), so no fix was needed there.

## Verification
- Validated all 5 usages of `create_reset_token` are updated.
- Verified `validate_reset_token` logic matches the new token format.
- Checked `invitation_service` for org users and confirmed token generation is correct (uses `secrets` and returns string directly).

## Container Wiring Fixes (Expanded)
- [x] Fixed `AdminUsersContainer` dependency injection for `AdminUserRepositoryImpl` (missing `password_service` & `jwt_service`).
- [x] Fixed `AdminUsersContainer` dependency injection for `OrgUserRepositoryImpl` (missing `password_service` & `jwt_service`).
- [x] Fixed `OrgUsersContainer` dependency injection for `OrgUserRepositoryImpl` (missing `password_service` & `jwt_service`).
- [x] Wired `security` and `unified_password_service` in `ApplicationContainer` for `AdminUsersContainer`.
- [x] Wired `unified_password_service`, `jwt_service`, and `hybrid_auth_service` in `ApplicationContainer` for `OrgUsersContainer`.
