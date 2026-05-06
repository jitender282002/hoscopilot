from __future__ import annotations

import base64
import hashlib
from typing import Any, Dict, List

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


class JWKSRegistry:
    """
    Central in-memory registry for RSA keypairs used for JWT signing.

    Supports:
      - Multiple keys (rotation)
      - Exporting JWKS (public keys only)
      - Fetching private/public keys for signing and verification
    """

    def __init__(self) -> None:
        self._keys: Dict[str, Dict[str, Any]] = {}
        # Structure:
        # {
        #   "kid123": {
        #        "private": <private key obj>,
        #        "public": <public key obj>
        #   }
        # }

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------
    def register_keypair(
        self,
        *,
        key_id: str,
        private_key,
        public_key,
    ) -> None:
        """
        Register (or replace) an RSA keypair in the registry.
        """
        self._keys[key_id] = {"private": private_key, "public": public_key}

    # ------------------------------------------------------------------
    # Accessors
    # ------------------------------------------------------------------
    def get_private_key(self, key_id: str):
        if key_id not in self._keys:
            raise KeyError(f"Private key not found for KID '{key_id}'")
        return self._keys[key_id]["private"]

    def get_public_key(self, key_id: str):
        if key_id not in self._keys:
            raise KeyError(f"Public key not found for KID '{key_id}'")
        return self._keys[key_id]["public"]

    def all_public_keys(self):
        return {kid: entry["public"] for kid, entry in self._keys.items()}

    # ------------------------------------------------------------------
    # JWKS Export
    # ------------------------------------------------------------------
    def export_public_jwks(self) -> Dict[str, Any]:
        """
        Export all registered public keys in JWKS format.
        """
        jwk_list: List[Dict[str, Any]] = []

        for kid, entry in self._keys.items():
            pub: rsa.RSAPublicKey = entry["public"]
            numbers = pub.public_numbers()

            jwk_list.append(
                {
                    "kty": "RSA",
                    "use": "sig",
                    "alg": "RS256",
                    "kid": kid,
                    "n": self._b64_uint(numbers.n),
                    "e": self._b64_uint(numbers.e),
                }
            )

        return {"keys": jwk_list}

    # ------------------------------------------------------------------
    # JWKS for standalone PEM (no registry needed)
    # ------------------------------------------------------------------
    def build_jwks_for_pem(
        self, public_pem: str, kid: str, alg: str = "RS256"
    ) -> Dict[str, Any]:
        """
        Build JWKS from a standalone PEM public key string.
        """
        pub = serialization.load_pem_public_key(public_pem.encode("utf-8"))

        if not isinstance(pub, rsa.RSAPublicKey):
            raise ValueError("Provided key is not a valid RSA public key")

        numbers = pub.public_numbers()

        return {
            "keys": [
                {
                    "kty": "RSA",
                    "use": "sig",
                    "alg": alg,
                    "kid": kid,
                    "n": self._b64_uint(numbers.n),
                    "e": self._b64_uint(numbers.e),
                }
            ]
        }

    # ------------------------------------------------------------------
    # Deterministic KID from PEM
    # ------------------------------------------------------------------
    @staticmethod
    def public_pem_to_kid(public_pem: str) -> str:
        """
        Deterministic and stable KID from a PEM public key.
        """
        digest = hashlib.sha256(public_pem.encode("utf-8")).hexdigest()
        return f"rsa-{digest[:16]}"

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _b64_uint(value: int) -> str:
        """
        Base64-url encoding for RSA modulus/exponent integers.
        """
        raw = value.to_bytes((value.bit_length() + 7) // 8 or 1, byteorder="big")
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
