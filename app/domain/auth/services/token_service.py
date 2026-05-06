"""Token service implementation."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Union
from uuid import UUID, uuid4

from jose import JWTError, jwt

from app.core.config import Settings
from app.core.exceptions import (
    InvalidTokenError,
    TokenError,
    TokenExpiredError,
    TokenRevokedError,
)
from app.domain.auth.interfaces.token_blacklist_service import ITokenBlacklistService
from app.domain.auth.interfaces.token_service import ITokenService
from app.domain.auth.value_objects import TokenType

logger = logging.getLogger(__name__)


class TokenService(ITokenService):
    """Service for handling JWT tokens.
    
    This service provides functionality for creating, verifying, and revoking
    JWT tokens, as well as managing token blacklisting.
    """

    def __init__(
        self,
        settings: Settings,
        token_blacklist: ITokenBlacklistService,
    ) -> None:
        """Initialize token service.

        Args:
            settings: Application settings
            token_blacklist: Token blacklist service for token revocation
        """
        self._settings = settings
        self._token_blacklist = token_blacklist
        self._algorithm = settings.JWT_ALGORITHM
        self._secret_key = settings.JWT_SECRET_KEY
        self._access_token_expire_seconds = settings.JWT_ACCESS_TOKEN_EXPIRE_SECONDS
        self._refresh_token_expire_days = settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
        
        logger.info(
            f"TokenService initialized with algorithm={self._algorithm}, "
            f"access_token_ttl={self._access_token_expire_seconds}s, "
            f"refresh_token_ttl={self._refresh_token_expire_days}d"
        )

    async def create_token(
        self,
        subject: Dict[str, Any],
        token_type: TokenType = TokenType.ACCESS,
        expires_delta: Optional[timedelta] = None,
        **extra_claims: Any,
    ) -> str:
        """Create a new JWT token.

        Args:
            subject: Subject to include in the token (must contain 'sub' claim)
            token_type: Type of token to create (access/refresh)
            expires_delta: Optional expiration time delta
            **extra_claims: Additional claims to include in the token

        Returns:
            str: Encoded JWT token

        Raises:
            ValueError: If subject doesn't contain 'sub' claim
            TokenError: If token creation fails
        """
        if not subject.get("sub"):
            raise TokenError("Subject must contain 'sub' claim")

        try:
            now = datetime.now(timezone.utc)
            jti = str(uuid4())
            user_id = str(subject["sub"])

            # Set expiration time
            if expires_delta:
                expire = now + expires_delta
            elif token_type == TokenType.REFRESH:
                expire = now + timedelta(days=self._refresh_token_expire_days)
            else:
                expire = now + timedelta(seconds=self._access_token_expire_seconds)

            # Create token data
            to_encode = {
                **subject,
                "exp": expire,
                "iat": now,
                "nbf": now,
                "jti": jti,
                "type": token_type.value,
                "iss": self._settings.JWT_ISSUER or "acuron",
                "aud": self._settings.JWT_AUDIENCE or "acuron",
                **extra_claims,
            }

            logger.debug(
                f"Creating {token_type.value} token for user {user_id} "
                f"expiring at {expire.isoformat()}"
            )

            encoded_jwt = jwt.encode(
                to_encode,
                self._secret_key,
                algorithm=self._algorithm,
            )
            
            logger.info(f"Created {token_type.value} token for user {user_id} (jti: {jti})")
            return encoded_jwt
            
        except JWTError as e:
            logger.error(f"Failed to create token: {e}", exc_info=True)
            raise TokenError("Failed to create token") from e
        except Exception as e:
            logger.error(f"Unexpected error creating token: {e}", exc_info=True)
            raise TokenError("Failed to create token") from e

    async def verify_token(
        self,
        token: str,
        token_type: Optional[TokenType] = None,
    ) -> Dict[str, Any]:
        """Verify a JWT token.

        Args:
            token: Token to verify
            token_type: Expected token type (access/refresh)

        Returns:
            Dict[str, Any]: Decoded token payload

        Raises:
            InvalidTokenError: If the token is invalid or malformed
            TokenExpiredError: If the token has expired
            TokenRevokedError: If the token has been revoked
        """
        if not token:
            raise InvalidTokenError("No token provided")

        try:
            # Get token ID for blacklist check
            jti = self._get_token_id(token)
            logger.debug(f"Verifying token with jti: {jti}")

            # Check if token is blacklisted
            if await self._token_blacklist.is_blacklisted(jti):
                logger.warning(f"Token {jti} is blacklisted")
                raise TokenRevokedError("Token has been revoked")

            # Decode to get payload for further checks
            payload = self._decode_token(token)

            # Check User Min-IAT blacklist
            user_id = payload.get("sub")
            if user_id:
                min_iat = await self._token_blacklist.get_user_min_iat(user_id)
                if min_iat > 0:
                    token_iat = payload.get("iat", 0)
                    if token_iat < min_iat:
                        logger.warning(
                            f"Token revoked by user-level invalidation "
                            f"(iat: {token_iat} < min: {min_iat})"
                        )
                        raise TokenRevokedError("Token has been revoked")
            
            # Verify token type if specified
            if token_type and payload.get("type") != token_type.value:
                logger.warning(
                    f"Token type mismatch: expected {token_type.value}, "
                    f"got {payload.get('type')}"
                )
                raise InvalidTokenError(
                    f"Invalid token type: {payload.get('type')}"
                )

            logger.debug(f"Token verified successfully for user {payload.get('sub')}")
            return payload

        except jwt.ExpiredSignatureError as e:
            logger.warning(f"Token {jti} has expired")
            raise TokenExpiredError("Token has expired") from e
            
        except jwt.JWTClaimsError as e:
            logger.warning(f"Invalid token claims: {e}")
            raise InvalidTokenError("Invalid token claims") from e
            
        except JWTError as e:
            logger.warning(f"Token validation failed: {e}")
            raise InvalidTokenError("Invalid token") from e
            
        except Exception as e:
            logger.error(f"Unexpected error verifying token: {e}", exc_info=True)
            raise TokenError("Failed to verify token") from e

    async def revoke_token(
        self,
        token: str,
        reason: Optional[str] = None,
    ) -> bool:
        """Revoke a token by adding it to the blacklist.

        Args:
            token: Token to revoke
            reason: Optional reason for revocation (for logging)

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # First verify the token to get its claims
            try:
                payload = self._decode_token(token)
                jti = payload["jti"]
                user_id = payload["sub"]
                token_type = TokenType(payload.get("type", TokenType.ACCESS))
            except (JWTError, KeyError) as e:
                logger.warning(f"Cannot revoke invalid token: {e}")
                return False

            logger.info(
                f"Revoking {token_type.value} token for user {user_id} "
                f"(jti: {jti}, reason: {reason or 'not specified'})"
            )

            # Add to blacklist
            return await self._token_blacklist.blacklist_token(
                jti=jti,
                user_id=user_id,
                token_type=token_type,
                reason=reason,
            )
            
        except Exception as e:
            logger.error(f"Failed to revoke token: {e}", exc_info=True)
            return False

    async def revoke_all_tokens(
        self,
        user_id: Union[UUID, str],
        reason: Optional[str] = None,
    ) -> bool:
        """Revoke all tokens for a specific user.

        This will invalidate all tokens (both access and refresh) for the user.

        Args:
            user_id: User ID
            reason: Optional reason for revocation (for logging)

        Returns:
            bool: True if successful, False otherwise
        """
        user_id_str = str(user_id)
        logger.info(
            f"Revoking all tokens for user {user_id_str} "
            f"(reason: {reason or 'not specified'})"
        )
        
        try:
            result = await self._token_blacklist.blacklist_user_tokens(
                user_id=user_id_str,
                reason=reason or "User requested token revocation",
            )
            
            if result:
                logger.info(f"Successfully revoked all tokens for user {user_id_str}")
            else:
                logger.warning(f"Failed to revoke tokens for user {user_id_str}")
                
            return result
            
        except Exception as e:
            logger.error(
                f"Error revoking tokens for user {user_id_str}: {e}",
                exc_info=True
            )
            return False

    def get_token_expiration(
        self,
        token: str,
    ) -> Optional[datetime]:
        """Get the expiration time of a token.

        This method doesn't verify the token signature, it only decodes it
        to extract the expiration time.

        Args:
            token: Token to check

        Returns:
            Optional[datetime]: Expiration time if available, None if the token
                              is invalid or doesn't have an expiration claim
        """
        try:
            # Use get_unverified_claims to avoid signature verification
            payload = jwt.get_unverified_claims(token)
            if "exp" not in payload:
                logger.debug("Token does not have expiration claim")
                return None
                
            exp_timestamp = payload["exp"]
            expiration = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
            
            logger.debug(
                f"Token expires at {expiration.isoformat()} "
                f"(in {(expiration - datetime.now(timezone.utc)).total_seconds():.0f} seconds)"
            )
            
            return expiration
            
        except JWTError as e:
            logger.debug(f"Failed to get token expiration: {e}")
            return None
        except Exception as e:
            logger.warning(f"Unexpected error getting token expiration: {e}")
            return None

    def _decode_token(self, token: str) -> Dict[str, Any]:
        """Decode and verify a JWT token.
        
        Args:
            token: JWT token to decode
            
        Returns:
            Dict[str, Any]: Decoded token payload
            
        Raises:
            JWTError: If the token is invalid, expired, or malformed
        """
        return jwt.decode(
            token,
            self._secret_key,
            algorithms=[self._algorithm],
            options={
                "verify_signature": True,  # Verify the signature
                "verify_exp": True,       # Verify expiration
                "verify_nbf": True,       # Verify not before
                "verify_iat": True,       # Verify issued at
                "verify_aud": bool(self._settings.JWT_AUDIENCE),  # Verify audience if configured
                "verify_iss": bool(self._settings.JWT_ISSUER),    # Verify issuer if configured
            },
            audience=self._settings.JWT_AUDIENCE,
            issuer=self._settings.JWT_ISSUER,
        )

    def _get_token_id(self, token: str) -> str:
        """Extract the JTI (JWT ID) from a token without verifying it.
        
        Args:
            token: JWT token
            
        Returns:
            str: The JTI claim from the token
            
        Raises:
            InvalidTokenError: If the token is invalid or doesn't contain a JTI
        """
        try:
            unverified_claims = jwt.get_unverified_claims(token)
            if "jti" not in unverified_claims:
                raise KeyError("Missing JTI claim")
                
            jti = unverified_claims["jti"]
            if not isinstance(jti, str) or not jti.strip():
                raise InvalidTokenError("Invalid JTI format")
                
            return jti
            
        except JWTError as e:
            logger.warning(f"Failed to extract JTI from token: {e}")
            raise InvalidTokenError("Invalid token format") from e
            
        except (KeyError, ValueError) as e:
            logger.warning(f"Token missing or has invalid JTI: {e}")
            raise InvalidTokenError("Invalid token: missing or invalid JTI") from e
            
        except Exception as e:
            logger.error(f"Unexpected error extracting JTI: {e}", exc_info=True)
            raise InvalidTokenError("Failed to process token") from e

    async def refresh_access_token(
        self,
        refresh_token: str,
        rotate_refresh_token: bool = True,
    ) -> Dict[str, str]:
        """Refresh an access token using a refresh token.

        Args:
            refresh_token: Valid refresh token
            rotate_refresh_token: Whether to rotate the refresh token (recommended for security)

        Returns:
            Dict[str, str]: New tokens (access_token, refresh_token if rotated)

        Raises:
            InvalidTokenError: If the refresh token is invalid
            TokenExpiredError: If the refresh token has expired
            TokenRevokedError: If the refresh token has been revoked
        """
        try:
            # Verify the refresh token
            payload = await self.verify_token(refresh_token, TokenType.REFRESH)
            user_id = payload.get("sub")
            
            if not user_id:
                raise InvalidTokenError("Refresh token missing user ID")

            logger.info(f"Refreshing access token for user {user_id}")

            # Extract user claims for new tokens
            user_claims = {
                "sub": user_id,
                "role": payload.get("role"),
                "user_type": payload.get("user_type"),
                "email": payload.get("email"),
            }

            # Create new access token
            new_access_token = await self.create_token(
                subject=user_claims,
                token_type=TokenType.ACCESS,
            )

            result = {"access_token": new_access_token}

            # Rotate refresh token if requested (recommended for security)
            if rotate_refresh_token:
                # Revoke old refresh token
                await self.revoke_token(refresh_token, reason="Token rotation")
                
                # Create new refresh token
                new_refresh_token = await self.create_token(
                    subject=user_claims,
                    token_type=TokenType.REFRESH,
                )
                result["refresh_token"] = new_refresh_token
                
                logger.info(f"Rotated refresh token for user {user_id}")

            return result

        except (TokenExpiredError, TokenRevokedError, InvalidTokenError):
            raise
        except Exception as e:
            logger.error(f"Failed to refresh access token: {e}", exc_info=True)
            raise TokenError("Failed to refresh access token") from e

    async def introspect_token(
        self,
        token: str,
    ) -> Dict[str, Any]:
        """Introspect a token to get its metadata without full verification.

        Args:
            token: Token to introspect

        Returns:
            Dict[str, Any]: Token metadata including active status, claims, etc.
        """
        try:
            # Get unverified claims first
            unverified_claims = jwt.get_unverified_claims(token)
            jti = unverified_claims.get("jti", "")
            user_id = unverified_claims.get("sub", "")
            
            # Check if blacklisted
            is_blacklisted = await self._token_blacklist.is_blacklisted(jti)
            
            # Check user-level blacklist
            user_blacklisted = False
            if user_id:
                min_iat = await self._token_blacklist.get_user_min_iat(user_id)
                if min_iat > 0:
                    token_iat = unverified_claims.get("iat", 0)
                    user_blacklisted = token_iat < min_iat

            # Try to verify token
            active = False
            verified_payload = None
            error = None
            
            try:
                verified_payload = await self.verify_token(token)
                active = True
            except TokenExpiredError:
                error = "token_expired"
            except TokenRevokedError:
                error = "token_revoked"
            except InvalidTokenError as e:
                error = f"invalid_token: {str(e)}"
            except Exception as e:
                error = f"verification_error: {str(e)}"

            exp_timestamp = unverified_claims.get("exp")
            expiration = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc) if exp_timestamp else None

            return {
                "active": active,
                "jti": jti,
                "sub": user_id,
                "token_type": unverified_claims.get("type"),
                "exp": expiration.isoformat() if expiration else None,
                "iat": datetime.fromtimestamp(unverified_claims.get("iat"), tz=timezone.utc).isoformat() if unverified_claims.get("iat") else None,
                "is_blacklisted": is_blacklisted,
                "user_blacklisted": user_blacklisted,
                "error": error,
                "claims": verified_payload if active else unverified_claims,
            }

        except Exception as e:
            logger.error(f"Failed to introspect token: {e}", exc_info=True)
            return {
                "active": False,
                "error": f"introspection_failed: {str(e)}",
            }

    async def verify_tokens_batch(
        self,
        tokens: list[str],
        token_type: Optional[TokenType] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """Verify multiple tokens in batch.

        Args:
            tokens: List of tokens to verify
            token_type: Expected token type

        Returns:
            Dict[str, Dict[str, Any]]: Map of token (first 16 chars) to payload or error info
        """
        results = {}
        
        for token in tokens:
            token_key = token[:16] + "..." if len(token) > 16 else token
            
            try:
                payload = await self.verify_token(token, token_type)
                results[token_key] = {
                    "valid": True,
                    "payload": payload,
                }
            except TokenExpiredError:
                results[token_key] = {
                    "valid": False,
                    "error": "expired",
                }
            except TokenRevokedError:
                results[token_key] = {
                    "valid": False,
                    "error": "revoked",
                }
            except InvalidTokenError as e:
                results[token_key] = {
                    "valid": False,
                    "error": f"invalid: {str(e)}",
                }
            except Exception as e:
                results[token_key] = {
                    "valid": False,
                    "error": f"verification_failed: {str(e)}",
                }

        logger.debug(f"Batch verified {len(tokens)} tokens: {sum(1 for r in results.values() if r.get('valid'))} valid")
        return results

    async def get_active_tokens_count(
        self,
        user_id: Union[UUID, str],
    ) -> int:
        """Get count of active (non-revoked) tokens for a user.

        Note: This is an estimate based on blacklist status. 
        Actual active tokens may be less due to expiration.

        Args:
            user_id: User ID

        Returns:
            int: Estimated number of active tokens (0 if user-level blacklist is active)
        """
        try:
            # Check if user has user-level blacklist
            min_iat = await self._token_blacklist.get_user_min_iat(str(user_id))
            if min_iat > 0:
                # All tokens are revoked
                logger.debug(f"User {user_id} has user-level blacklist, 0 active tokens")
                return 0

            # We can't accurately count active tokens without a token registry
            # This would require additional infrastructure to track issued tokens
            logger.warning(
                f"Active token counting not fully implemented for user {user_id}. "
                "Consider implementing a token registry for accurate counts."
            )
            return -1  # Indicates feature not fully implemented

        except Exception as e:
            logger.error(f"Failed to get active tokens count for user {user_id}: {e}", exc_info=True)
            return -1

    async def validate_token_claims(
        self,
        token: str,
        required_claims: Dict[str, Any],
    ) -> bool:
        """Validate that a token contains specific claims with expected values.

        Args:
            token: Token to validate
            required_claims: Dictionary of claim names and expected values

        Returns:
            bool: True if all claims match, False otherwise
        """
        try:
            payload = await self.verify_token(token)
            
            for claim_name, expected_value in required_claims.items():
                actual_value = payload.get(claim_name)
                
                if actual_value != expected_value:
                    logger.debug(
                        f"Claim validation failed: {claim_name} = {actual_value}, "
                        f"expected {expected_value}"
                    )
                    return False

            logger.debug("All required claims validated successfully")
            return True

        except Exception as e:
            logger.warning(f"Token claim validation failed: {e}")
            return False
