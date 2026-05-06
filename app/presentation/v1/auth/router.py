"""Authentication router.

This module contains all authentication-related API endpoints.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.presentation.v1.auth import password_reset
from app.presentation.v1.auth.dependencies import get_rsa_key_manager
from app.presentation.v1.auth.token_router import router as token_router

if TYPE_CHECKING:
    from app.core.security.jwt_rsa import RSAKeyManager

# Main router that includes all auth sub-routers
router = APIRouter(prefix="/auth")

# Include sub-routers
router.include_router(token_router)
router.include_router(password_reset.router)

# JWKS router for key management
jwks_router = APIRouter(
    prefix="/jwks",
    tags=["JWKS"],
)


@jwks_router.get("/public")
async def get_public_jwks(rsa: RSAKeyManager = Depends(get_rsa_key_manager)):
    """Get the public JSON Web Key Set (JWKS) for token verification."""
    return JSONResponse(content=rsa.get_jwks())


@jwks_router.post(
    "/rotate",
    summary="Rotate RSA keypair",
    responses={
        200: {"description": "Key rotation successful"},
    },
)
async def rotate_keypair(rsa: RSAKeyManager = Depends(get_rsa_key_manager)):
    """Rotate the RSA keypair used for signing JWT tokens.

    This endpoint generates a new RSA keypair and updates the JWKS. Existing tokens
    will continue to validate if they haven't expired.
    """
    rsa.rotate_keys()
    return {"status": "ok", "message": "RSA keypair rotated"}


# Include JWKS routes under /v1/auth/jwks
router.include_router(jwks_router)
