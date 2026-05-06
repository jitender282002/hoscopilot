"""Password Reset Tokens API Router."""

from fastapi import APIRouter, Depends, status, HTTPException, Request
from loguru import logger

from app.application.admin_users.dto.request.auth import (
    RequestPasswordResetDTO,
    ResetPasswordDTO,
)
from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.presentation.v1.admin_users.dependencies import (
    request_password_reset_use_case,
    reset_password_use_case,
)

router = APIRouter(
    prefix="/password-reset-tokens",
    tags=[" Password Reset"],
    responses={
        400: {"description": "Bad Request"},
        404: {"description": "Resource not found"},
        500: {"description": "Internal Server Error"},
    },
)


@router.post(
    "/forgot-password",
    status_code=status.HTTP_200_OK,
    summary="Request Password Reset",
    description="Send a password reset email to the specified email address. "
                "For security, always returns success even if email doesn't exist.",
)
async def forgot_password(
    payload: RequestPasswordResetDTO,
    request: Request,
    use_case=Depends(request_password_reset_use_case),
) -> dict:
    """
    Request a password reset link.

    - **email**: Email address to send reset link to
    - **recaptcha_token**: Optional reCAPTCHA token for rate limiting

    Returns a success message regardless of whether the email exists (for security).
    """
    try:
        # Get reset base URL from settings or use default
        settings = request.app.state.container.settings()
        reset_base_url = getattr(
            settings,
            "ADMIN_PASSWORD_RESET_URL",
            "http://localhost:3000/acuron/reset-password",
        )

        result = await use_case.execute(payload, reset_base_url)
        return result
    except Exception as e:
        logger.error(f"Error in forgot-password: {str(e)}", exc_info=True)
        # Always return success for security (don't reveal if email exists)
        return {
            "message": "If an account with that email exists, a password reset link has been sent."
        }


@router.post(
    "/reset-password",
    response_model=AdminResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Reset Password",
    description="Reset password using a valid reset token.",
    responses={
        400: {"description": "Invalid or expired token"},
        404: {"description": "User not found"},
    },
)
async def reset_password(
    payload: ResetPasswordDTO,
    use_case=Depends(reset_password_use_case),
) -> AdminResponseDTO:
    """
    Reset password using a valid reset token.

    - **token**: Password reset token from email
    - **new_password**: New password (min 8 chars, must contain uppercase and number)
    - **confirm_password**: Confirmation of new password

    Returns the updated admin user data.
    """
    try:
        result = await use_case.execute(payload)
        return result
    except ValueError as e:
        logger.warning(f"Password reset failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Error in reset-password: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while resetting password",
        )
