from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional, TYPE_CHECKING
from uuid import uuid4

from jose import jwt
from jose.exceptions import ExpiredSignatureError, JWTClaimsError, JWSError, JWTError

from app.core.models.token import TokenPayload, TokenType
from .token_blacklist import TokenBlacklist
from .. import Settings

if TYPE_CHECKING:
    from app.core.security import JWKSRegistry
    from app.core.security.rsa_keys import RSAKeyManager

logger = logging.getLogger(__name__)


class JWTService:
    def __init__(
        self,
        rsa_key_manager: RSAKeyManager,
        jwks_registry: JWKSRegistry,
        settings: Settings,
        token_blacklist: Optional[TokenBlacklist] = None,
    ) -> None:
        self.rsa_key_manager = rsa_key_manager
        self.jwks_registry = jwks_registry
        self.settings = settings
        self.token_blacklist = token_blacklist

        self.algorithm = self.settings.JWT_ALGORITHM
        self.allowed_algorithms = self.settings.JWT_ALLOWED_ALGORITHMS
        self.issuer = self.settings.JWT_ISSUER or None
        self.audience = self.settings.JWT_AUDIENCE or None

        # default time leeway
        self.leeway = int(getattr(self.settings, "JWT_LEEWAY_SECONDS", 0))

        # Validate algorithm is in allowed list
        if self.algorithm not in self.allowed_algorithms:
            raise ValueError(
                f"JWT algorithm {self.algorithm} not in allowed algorithms: {self.allowed_algorithms}"
            )

        # Validate key availability
        private_key = self.rsa_key_manager.get_private_key()
        public_key = self.rsa_key_manager.get_public_key()

        # For HS algorithms, ensure secret key is available
        if self.algorithm.startswith("HS") and not self.settings.JWT_SECRET_KEY:
            raise ValueError("JWT_SECRET_KEY is required for HS algorithms")

        if not (self.algorithm.startswith("HS") or (private_key and public_key)):
            logger.warning(
                "JWT configured with %s but RSA keys may be missing",
                self.algorithm,
            )

    async def is_blacklisted(self, jti: str) -> bool:
        """Check if token is blacklisted."""
        if self.token_blacklist is None:
            return False
        return await self.token_blacklist.is_blacklisted(jti)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _now(self) -> int:
        return int(datetime.now(timezone.utc).timestamp())

    def _kid(self) -> Optional[str]:
        """
        Get key ID from RSA key manager.
        """
        return self.rsa_key_manager.get_kid()

    @property
    def _private_pem(self) -> Optional[str]:
        """Get private key from RSA manager."""
        return self.rsa_key_manager.get_private_key()

    @property
    def _public_pem(self) -> Optional[str]:
        """Get public key from RSA manager."""
        return self.rsa_key_manager.get_public_key()

    # ------------------------------------------------------------------
    # Token creation
    # ------------------------------------------------------------------
    def create_token(
        self,
        subject: Dict[str, Any],
        expires_in: Optional[int] = None,
        token_type: TokenType = TokenType.ACCESS,
        jti: Optional[str] = None,
        **extra_claims: Any,
    ) -> str:
        """Create a new JWT token.

        Args:
            subject: Subject claims including user information
            expires_in: Token expiration in seconds
            token_type: Type of token (access, refresh, etc.)
            jti: Optional JWT ID
            **extra_claims: Additional claims to include in the token

        Returns:
            str: The encoded JWT token

        Raises:
            ValueError: If required claims are missing or invalid
        """
        # Validate required claims
        required_claims = ["sub", "role", "user_type"]
        missing_claims = [claim for claim in required_claims if claim not in subject]
        if missing_claims:
            raise ValueError(f"Missing required claims: {', '.join(missing_claims)}")

        # Ensure user_type is valid
        try:
            from app.domain.enums.user_type import UserType

            UserType(subject["user_type"])
        except (ValueError, KeyError) as e:
            raise ValueError(f"Invalid user_type: {subject.get('user_type')}") from e
        from app.core.permissions import get_user_permissions

        # Ensure we have a CurrentUser object for permission checking
        from app.core.auth import CurrentUser

        if not isinstance(subject, (dict, CurrentUser)):
            raise ValueError(
                "Subject must be either a dictionary or CurrentUser instance"
            )

        # Convert dict to CurrentUser if needed
        user_obj = (
            subject
            if isinstance(subject, CurrentUser)
            else CurrentUser(
                sub=subject.get("sub"),
                role=subject.get("role"),
                user_type=subject.get("user_type"),
                tenant_id=subject.get("tenant_id"),
                email=subject.get("email"),
                name=subject.get("name"),
                organization_id=subject.get("organization_id"),
            )
        )

        # Get permissions using the CurrentUser object
        role = user_obj.role
        permissions = []
        if role:
            permissions = [p.value for p in get_user_permissions(user_obj)]

        # Update subject with role and permissions
        if isinstance(subject, dict):
            subject["role"] = role
            subject["permissions"] = permissions

        now = self._now()
        # Prepare token claims
        exp = now + (
            expires_in
            if expires_in is not None
            else self.settings.JWT_ACCESS_TOKEN_EXPIRE_SECONDS
        )

        # Ensure consistent claim values
        subject_claims = subject.copy()

        # Convert enums to their values
        for key, value in subject_claims.items():
            if hasattr(value, "value"):
                subject_claims[key] = value.value

        claims = {
            "iss": self.issuer,
            "aud": self.audience,
            "iat": now,
            "nbf": now,
            "exp": exp,
            "jti": jti or str(uuid4()),
            "type": token_type.value,
            **subject_claims,
            **extra_claims,
        }

        headers = {}

        kid = getattr(self.settings, "JWT_KID", None) or self._kid()
        if kid:
            headers["kid"] = kid

        key = (
            self.settings.JWT_SECRET_KEY.get_secret_value()
            if self.algorithm.startswith("HS") and self.settings.JWT_SECRET_KEY
            else self._private_pem
        )

        token = jwt.encode(claims, key, algorithm=self.algorithm, headers=headers)
        return token

    def create_access_token(
        self, subject: Dict[str, Any], expires_in: Optional[int] = None
    ) -> str:
        return self.create_token(
            subject, expires_in=expires_in, token_type=TokenType.ACCESS
        )

    def create_refresh_token(self, subject: Dict[str, Any]) -> str:
        days = int(self.settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
        return self.create_token(
            subject, expires_in=days * 86400, token_type=TokenType.REFRESH
        )

    # ------------------------------------------------------------------
    # Decode
    # ------------------------------------------------------------------
    async def decode_token(
        self,
        token: str,
        verify_exp: bool = True,
        verify_aud: bool = True,
        leeway: Optional[int] = None,
        check_blacklist: bool = True,
    ) -> TokenPayload:
        """Decode and validate a JWT token.

        Args:
            token: The JWT token to decode and validate
            verify_exp: Whether to verify token expiration
            verify_aud: Whether to verify the audience claim
            leeway: Time in seconds to allow for clock skew
            check_blacklist: Whether to check if the token is blacklisted

        Returns:
            TokenPayload: The decoded and validated token payload

        Raises:
            ExpiredSignatureError: If the token has expired
            JWTError: If the token is invalid, malformed, or has invalid claims
            JWTClaimsError: If the token has invalid claims
            JWSError: If there's an error with the token signature
        """
        if not token or not isinstance(token, str):
            raise JWTError("Invalid token: Token is required and must be a string")

        try:
            # Configure token validation options
            options = {
                "verify_exp": verify_exp,
                "verify_aud": verify_aud,
                "verify_iss": True,
                "verify_signature": True,
                "leeway": int(leeway) if leeway is not None else self.leeway,
            }

            key = (
                self.settings.JWT_SECRET_KEY.get_secret_value()
                if self.algorithm.startswith("HS") and self.settings.JWT_SECRET_KEY
                else self._public_pem
            )

            # Check blacklist if requested
            if check_blacklist and self.token_blacklist:
                try:
                    unverified_claims = jwt.get_unverified_claims(token)
                    jti = unverified_claims.get("jti")
                    if jti and await self.token_blacklist.is_blacklisted(jti):
                        raise JWTError("Token has been revoked")
                except JWTError:
                    # Ignore error here, it will be caught during full validation
                    pass

            # Decode and validate the token
            try:
                payload = jwt.decode(
                    token,
                    key,
                    algorithms=self.allowed_algorithms,  # Use allowed algorithms instead of single algorithm
                    issuer=self.issuer,
                    audience=self.audience if (verify_aud and self.audience) else None,
                    options=options,
                )

                # Additional validation for required claims
                required_claims = ["sub", "role", "user_type", "jti"]
                logger.debug(
                    f"Token decoded successfully for subject: {payload.get('sub')}"
                )
                for claim in required_claims:
                    if claim not in payload:
                        logger.error(f"Missing claim '{claim}' in token")
                        raise JWTError(f"Missing required claim: {claim}")

                # Validate token type
                token_type = payload.get("type")
                if not token_type or token_type not in [
                    "access",
                    "refresh",
                    "password_reset",
                ]:
                    logger.error(f"Invalid token type: {token_type}")
                    raise JWTError(f"Invalid token type: {token_type}")

                # Validate user_type
                try:
                    from app.domain.enums.user_type import UserType

                    UserType(payload["user_type"])
                except (ValueError, KeyError) as e:
                    logger.error(
                        f"Invalid user_type in token: {payload.get('user_type')}"
                    )
                    raise JWTError(
                        f"Invalid user_type: {payload.get('user_type')}"
                    ) from e

                # Validate role based on user_type
                if not isinstance(payload["role"], str):
                    raise JWTError("Role must be a string")

                # Additional validation for admin users
                if payload["user_type"] == UserType.ADMIN.value and not payload.get(
                    "is_superuser"
                ):
                    payload["is_superuser"] = False

                token_payload = TokenPayload(**payload)

                # Post-decode blacklist check (User Min-IAT)
                # This ensures invalidation by user_id works even if JTI check passed
                if check_blacklist and self.token_blacklist and token_payload.sub:
                    min_iat = await self.token_blacklist.get_user_min_iat(
                        token_payload.sub
                    )
                    if min_iat > 0:
                        token_iat = token_payload.iat
                        if token_iat < min_iat:
                            logger.warning(
                                f"Token revoked by user-level invalidation (iat: {token_iat} < min: {min_iat})"
                            )
                            raise JWTError("Token has been revoked")

                return token_payload

            except ExpiredSignatureError as e:
                logger.warning("Token has expired: %s", str(e))
                raise
            except JWTClaimsError as e:
                logger.warning("Invalid token claims: %s", str(e))
                raise
            except JWSError as e:
                logger.warning("Token signature verification failed: %s", str(e))
                raise
            except JWTError as e:
                logger.warning("Token validation failed: %s", str(e))
                raise
            except Exception as e:
                logger.error(
                    "Unexpected error during token validation: %s",
                    str(e),
                    exc_info=True,
                )
                raise JWTError("Token validation failed") from e

        except Exception as e:
            logger.error(
                "Unexpected error during token validation: %s", str(e), exc_info=True
            )
            raise JWTError(
                "An unexpected error occurred during token validation"
            ) from e

    async def decode_token_async(
        self,
        token: str,
        verify_exp: bool = True,
        verify_aud: bool = True,
        leeway: Optional[int] = None,
        check_blacklist: bool = True,
    ) -> TokenPayload:
        """Async version of decode_token with blacklist support.

        Args:
            token: The JWT token to decode and validate
            verify_exp: Whether to verify token expiration
            verify_aud: Whether to verify the audience claim
            leeway: Time in seconds to allow for clock skew
            check_blacklist: Whether to check if the token is blacklisted

        Returns:
            TokenPayload: The decoded and validated token payload

        Raises:
            JWTError: If the token is invalid or has been blacklisted
        """
        return await self.decode_token(
            token, verify_exp, verify_aud, leeway, check_blacklist
        )

    # ------------------------------------------------------------------
    # Verify
    # ------------------------------------------------------------------
    def verify_token(self, payload: TokenPayload, verify_exp: bool = True) -> bool:
        """
        Verify token claims without re-decoding.
        Useful for already decoded tokens that need validation.
        """
        now = self._now()

        # Check expiration if requested
        if verify_exp and payload.exp < now:
            return False

        # Verify issuer if configured
        if self.issuer and getattr(payload, "iss", None) != self.issuer:
            return False

        # Verify audience if configured
        if self.audience and getattr(payload, "aud", None) != self.audience:
            return False

        # Verify token type
        if not getattr(payload, "type", None):
            return False

        return True

    # ------------------------------------------------------------------
    # Token Invalidation
    # ------------------------------------------------------------------
    async def invalidate_token(self, jti: str, ttl: Optional[int] = None) -> bool:
        """Invalidate a specific token by JTI.

        Delegates to TokenBlacklist if available. TTL is expected in seconds.
        """
        if not self.token_blacklist:
            return False
        # Delegate to the token blacklist API
        return await self.token_blacklist.blacklist_token(jti=jti, ttl=ttl)

    async def invalidate_user_tokens(
        self, user_id: str, ttl: Optional[int] = None
    ) -> bool:
        """Invalidate all tokens for a user.

        Delegates to TokenBlacklist to set a user-level min_iat marker (ttl in seconds).
        """
        if not self.token_blacklist:
            return False
        return await self.token_blacklist.blacklist_user_tokens(
            user_id=user_id, ttl=ttl
        )

    # ------------------------------------------------------------------
    # JWKS
    # ------------------------------------------------------------------
    def get_jwks(self) -> dict[str, list[Any]] | None | Any:
        """
        Return JWKS from RSA key manager.
        """
        return self.rsa_key_manager.get_jwks()
