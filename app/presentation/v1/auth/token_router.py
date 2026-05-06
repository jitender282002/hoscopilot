"""Token management router."""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.application.auth.dto.requests.token import (
    TokenRefreshRequestDTO,
    TokenRevokeRequestDTO,
    TokenVerifyRequestDTO,
    AdminRevokeTokensRequestDTO,
)
from app.application.auth.dto.responses.token import (
    TokenResponseDTO,
    TokenRevocationResponseDTO,
    TokenVerificationResponseDTO,
)
from app.domain.auth.interfaces.token_service import ITokenService
from app.domain.auth.value_objects import TokenType
from app.presentation.v1.auth.dependencies import (
    get_token_service,
    get_current_active_user,
    get_current_admin_user,
    http_bearer,
)

router = APIRouter(prefix="/v1/auth/token", tags=["Authentication"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post(
    "/refresh",
    response_model=TokenResponseDTO,
    status_code=status.HTTP_200_OK,
    operation_id="refresh_access_token",
    summary="Refresh access token",
    responses={
        200: {"description": "Successfully refreshed token"},
        400: {"description": "Invalid token or token type"},
        401: {"description": "Invalid or expired refresh token"},
    },
)
async def refresh_token(
    request: TokenRefreshRequestDTO,
    token_service: ITokenService = Depends(get_token_service),
):
    """Refresh an access token using a refresh token.
    
    This endpoint allows users to get a new access token using a valid refresh token.
    The refresh token will be invalidated after use.
    """
    try:
        # Verify the refresh token
        payload = await token_service.verify_token(
            request.refresh_token, token_type=TokenType.REFRESH
        )
        
        # Create new access token
        access_token = await token_service.create_token(
            subject={"sub": payload["sub"]},
            token_type=TokenType.ACCESS,
        )
        
        # Create new refresh token
        refresh_token = await token_service.create_token(
            subject={"sub": payload["sub"]},
            token_type=TokenType.REFRESH,
        )
        
        # Invalidate the old refresh token
        await token_service.revoke_token(request.refresh_token)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": 3600,  # 1 hour
            "expires_at": datetime.now(timezone.utc) + timedelta(hours=1),
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        ) from e


@router.post(
    "/revoke",
    response_model=TokenRevocationResponseDTO,
    status_code=status.HTTP_200_OK,
    operation_id="revoke_token_endpoint",
    summary="Revoke a token",
    responses={
        200: {"description": "Token successfully revoked"},
        400: {"description": "Invalid token"},
    },
)
async def revoke_token(
    request: TokenRevokeRequestDTO,
    token_service: ITokenService = Depends(get_token_service),
):
    """Revoke a specific token.
    
    This endpoint allows users to revoke a specific token, making it no longer valid.
    """
    success = await token_service.revoke_token(
        request.token,
        reason="User requested revocation"
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already revoked token",
        )
    
    return {
        "success": True,
        "message": "Token successfully revoked",
        "revoked_at": datetime.now(timezone.utc),
    }


@router.post(
    "/verify",
    response_model=TokenVerificationResponseDTO,
    status_code=status.HTTP_200_OK,
    operation_id="verify_token_endpoint",
    summary="Verify a token",
    responses={
        200: {"description": "Token is valid"},
        401: {"description": "Token is invalid or expired"},
    },
)
async def verify_token(
    request: TokenVerifyRequestDTO,
    token_service: ITokenService = Depends(get_token_service),
):
    """Verify if a token is valid.
    
    This endpoint checks if a token is valid and returns its basic information.
    """
    try:
        payload = await token_service.verify_token(request.token)
        expires_at = token_service.get_token_expiration(request.token)
        
        return {
            "valid": True,
            "expires_at": expires_at,
            "user_id": payload.get("sub"),
            "token_type": payload.get("type"),
        }
    except Exception:
        return {
            "valid": False,
            "expires_at": None,
            "user_id": None,
            "token_type": None,
        }


from fastapi.security import HTTPAuthorizationCredentials
from typing import Optional

@router.post(
    "/logout",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    operation_id="user_logout",
    summary="Logout the current user",
    responses={
        200: {"description": "Successfully logged out"},
        401: {"description": "Invalid or expired token"},
    },
)
async def logout(
    current_user: str = Depends(get_current_active_user),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer),
    token_service: ITokenService = Depends(get_token_service),
):
    """Logout the current user.
    
    This endpoint revokes the current access token, effectively logging out the user.
    """
    token = credentials.credentials if credentials else None
    if not token:
         raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
        )

    success = await token_service.revoke_token(
        token,
        reason="User logged out"
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already revoked token",
        )
    
    return {
        "success": True,
        "message": "Successfully logged out",
        "revoked_at": datetime.now(timezone.utc),
    }


@router.post(
    "/admin/revoke-all",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    operation_id="admin_revoke_user_tokens",
    summary="[Admin] Revoke all tokens for a user",
    responses={
        200: {"description": "All tokens for user revoked"},
        400: {"description": "Invalid user ID"},
        403: {"description": "Insufficient permissions"},
    },
)
async def admin_revoke_all_tokens(
    request: AdminRevokeTokensRequestDTO,
    token_service: ITokenService = Depends(get_token_service),
    current_user: str = Depends(get_current_admin_user),
):
    """[Admin] Revoke all tokens for a specific user.
    
    This endpoint allows administrators to revoke all tokens for a specific user.
    """
    
    success = await token_service.revoke_all_tokens(
        user_id=request.user_id,
        reason=request.reason or "Revoked by administrator",
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to revoke tokens",
        )
    
    return {
        "success": True,
        "message": f"All tokens for user {request.user_id} have been revoked",
        "revoked_at": datetime.now(timezone.utc),
    }
