from __future__ import annotations

import secrets
from typing import Any

from app.core.security.hashing import pwd_context
from app.domain.shared.value_objects.hashed_password import HashedPassword


class Argon2PasswordService:
    """
    Central password service using Argon2 hashing.
    Provides:
      - password hashing (Argon2)
      - verification
      - reset token generation
    """

    @staticmethod
    def hash(password: str) -> HashedPassword:
        if not password:
            raise ValueError("Password cannot be empty")
        hashed_string = pwd_context.hash(password)
        return HashedPassword(hashed_string)

    @staticmethod
    def verify(plain_password: str, hashed_password: Any) -> bool:
        """
        Verify a plain password against stored hash.

        Accepts:
          - raw hashed string
          - domain HashedPassword VO (has .raw())
          - pydantic/SecretStr-like (has .get_secret_value())
        Returns False on any error or invalid input.
        """
        if not plain_password or not hashed_password:
            return False
        try:
            # normalize hashed_password into a plain string
            if isinstance(hashed_password, str):
                hashed_val = hashed_password
            else:
                # domain VO: HashedPassword.raw()
                raw_fn = getattr(hashed_password, "raw", None)
                if callable(raw_fn):
                    hashed_val = raw_fn()
                else:
                    # pydantic SecretStr / similar: get_secret_value()
                    secret_fn = getattr(hashed_password, "get_secret_value", None)
                    if callable(secret_fn):
                        hashed_val = secret_fn()
                    else:
                        # last resort: string conversion
                        hashed_val = str(hashed_password)

            if isinstance(hashed_val, (str, bytes)):
                return pwd_context.verify(plain_password, hashed_val)
            return False
        except Exception:
            return False

    @staticmethod
    def generate_reset_token() -> str:
        return secrets.token_urlsafe(40)

    # ------------------------------------------------------------------
    # PasswordService Protocol Implementation
    # ------------------------------------------------------------------
    async def hash_password(self, password: str) -> str:
        """Async wrapper for hash method to satisfy PasswordService protocol."""
        return self.hash(password).value

    async def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Async wrapper for verify method to satisfy PasswordService protocol."""
        return self.verify(plain_password, hashed_password)

    async def validate_password_policy(self, password: str) -> dict[str, bool]:
        """Validate password against security policy."""
        # TODO: Implement actual policy check
        return {"valid": True, "length": len(password) >= 8}
