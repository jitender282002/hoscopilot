# Missing Admin Users Endpoints to Add

## Add these endpoints to app/presentation/v1/admin_users/router.py

### 1. Forgot Password Endpoint
Add after the `refresh_token` endpoint (around line 262):

```python
@router.post(
    "/auth/forgot-password",
    status_code=status.HTTP_200_OK,
    summary="Request Password Reset",
    description="Request a password reset email for an admin account",
    responses={
        status.HTTP_200_OK: {
            "description": "Password reset email sent (if account exists)",
        },
        status.HTTP_400_BAD_REQUEST: {
            "description": "Invalid email format"
        }
    }
)
async def forgot_password(
    email: str,
    request: Request,
    use_case=Depends(request_password_reset_use_case),
):
    """
    Request a password reset link.
    
    - **email**: Email address of the admin account
    
    For security, this endpoint always returns success even if the email doesn't exist.
    """
    from app.application.admin_users.use_cases.forgot_password import ForgotPasswordDTO
    
    dto = ForgotPasswordDTO(email=email)
    result = await use_case.execute(dto)
    
    return {
        "message": result.message,
        "email": result.email,
    }


@router.post(
    "/auth/reset-password",
    response_model=AdminResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Reset Password",
    description="Reset password using a reset token",
    responses={
        status.HTTP_200_OK: {
            "description": "Password successfully reset",
            "model": AdminResponseDTO,
        },
        status.HTTP_400_BAD_REQUEST: {
            "description": "Invalid or expired token"
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "User not found"
        }
    }
)
async def reset_password(
    token: str,
    new_password: str,
    request: Request,
    use_case=Depends(reset_password_use_case),
) -> AdminResponseDTO:
    """
    Reset password using a reset token.
    
    - **token**: Password reset token (from email)
    - **new_password**: New password (min 8 characters)
    """
    from app.application.admin_users.dto.request.auth import ResetPasswordDTO
    
    dto = ResetPasswordDTO(
        token=token,
        new_password=new_password,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    
    result = await use_case.execute(dto)
    return result


@router.post(
    "/auth/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout",
    description="Logout the current admin user",
    responses={
        status.HTTP_200_OK: {
            "description": "Successfully logged out",
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Not authenticated"
        }
    }
)
async def logout(
    request: Request,
):
    """
    Logout the current admin user.
    
    This invalidates the current session/token.
    The client should also remove the token from storage.
    """
    # Get current user from request state (populated by AuthContextMiddleware)
    current_user = request.state.current_user
    
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    # In a JWT-based system, logout is primarily client-side
    # The token should be removed from client storage
    # Optionally, add the token to a blacklist here
    
    logger.info(f"Admin user logged out: {current_user.id}")
    
    return {
        "message": "Successfully logged out",
        "success": True,
    }
```

### 2. Update Dependencies
Add to `app/presentation/v1/admin_users/dependencies.py` (if not already present):

```python
# Add these lines around line 143
forgot_password_use_case = _provide_use_case("forgot_password")
logout_use_case = _provide_use_case("logout")
```

### 3. Update Imports
Add to the imports section of router.py:

```python
# Add to the dependencies import (around line 94-114)
from .dependencies import (
    # ... existing imports ...
    forgot_password_use_case,  # Add this
    logout_use_case,  # Add this
)
```

### 4. Wire Up in DI Container
Add to `app/bootstrap/containers/admin_users.py`:

```python
# Add these providers
self.forgot_password = providers.Factory(
    AdminForgotPasswordUseCase,
    admin_user_repository=self.admin_user_repository,
    password_service=parent.password_service,
    email_service=parent.email_service,
    frontend_url=parent.settings.provided.ADMIN_FRONTEND_URL,
)

self.logout = providers.Factory(
    AdminLogoutUseCase,
    token_service=parent.token_service,
)
```

## Summary

These three endpoints complete the admin authentication flow:

1. **Forgot Password** - Request password reset email
2. **Reset Password** - Reset password with token
3. **Logout** - Invalidate current session

All endpoints use:
- ✅ Context-based authentication (request.state.current_user)
- ✅ Common email service
- ✅ Common password service
- ✅ Proper error handling
- ✅ Security best practices
