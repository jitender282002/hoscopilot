from __future__ import annotations

import logging
from typing import Optional, Tuple, TYPE_CHECKING

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core.config import Settings
from app.core.security.key_loader import KeyLoader

if TYPE_CHECKING:
    from app.core.security.jwks import JWKSRegistry

logger = logging.getLogger(__name__)


class RSAKeyManager:
    """
    RSA Key Management - handles key loading, generation, and caching.
    Delegates JWKS/KID operations to JWKSRegistry.
    """

    _private_pem: Optional[str] = None
    _public_pem: Optional[str] = None

    def __init__(
        self,
        key_loader: KeyLoader,
        settings: Settings,
        jwks_registry: "JWKSRegistry"
    ) -> None:
        self.key_loader = key_loader
        self.settings = settings
        self._jwks_registry = jwks_registry

    # ============================================================
    # Loaders (Env → File → None)
    # ============================================================

    def _load_pem(self, env_attr: str, path_attr: str) -> Optional[str]:
        """Load PEM using the injected KeyLoader."""
        # First try to get from environment variables
        val = getattr(self.settings, env_attr, None)
        if val:
            return val.replace("\\n", "\n")

        # If not in env vars, try to load from file path
        path = getattr(self.settings, path_attr, None)
        if path:
            try:
                return self.key_loader._read_key_file(path)
            except Exception as exc:
                logger.warning("Could not load PEM from %s (%s)", path, exc)

        return None

    def _load_private_pem(self) -> Optional[str]:
        return self._load_pem("JWT_PRIVATE_KEY", "JWT_PRIVATE_KEY_PATH")

    def _load_public_pem(self) -> Optional[str]:
        return self._load_pem("JWT_PUBLIC_KEY", "JWT_PUBLIC_KEY_PATH")

    # ============================================================
    # Initializer (load or auto-generate)
    # ============================================================

    def load_or_create_keys(self) -> Tuple[str, str]:
        """Load cached keys, or load from env/path, or auto-generate."""
        if self._private_pem and self._public_pem:
            return self._private_pem, self._public_pem

        priv = self._load_private_pem()
        pub = self._load_public_pem()

        if priv and pub:
            self._private_pem = priv
            self._public_pem = pub
            return priv, pub

        # Missing → auto-generate fresh keypair
        return self.rotate_keys(persist=True)

    # ============================================================
    # Rotation
    # ============================================================

    def rotate_keys(self, bits: int = 4096, persist: bool = True) -> Tuple[str, str]:
        """Generate new RSA keypair, update cache, optionally persist."""
        logger.info("Generating new RSA-%d keypair", bits)
        key = rsa.generate_private_key(
            public_exponent=65537, key_size=bits, backend=default_backend()
        )

        priv_pem = key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode("utf-8")

        pub_pem = (
            key.public_key()
            .public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
            .decode("utf-8")
        )

        self._private_pem = priv_pem
        self._public_pem = pub_pem

        # Persist keys to disk if paths are configured
        if persist:
            private_key_path = getattr(self.settings, "JWT_PRIVATE_KEY_PATH", None)
            public_key_path = getattr(self.settings, "JWT_PUBLIC_KEY_PATH", None)

            if private_key_path:
                try:
                    # Ensure parent directory exists
                    private_key_path.parent.mkdir(parents=True, exist_ok=True)
                    private_key_path.write_text(priv_pem)
                    logger.info(f"Private key persisted to {private_key_path}")
                except Exception as e:
                    logger.warning(f"Failed to persist private key to {private_key_path}: {e}")

            if public_key_path:
                try:
                    # Ensure parent directory exists
                    public_key_path.parent.mkdir(parents=True, exist_ok=True)
                    public_key_path.write_text(pub_pem)
                    logger.info(f"Public key persisted to {public_key_path}")
                except Exception as e:
                    logger.warning(f"Failed to persist public key to {public_key_path}: {e}")

        logger.info("RSA keypair generated and cached")
        return priv_pem, pub_pem

    # ============================================================
    # Accessors
    # ============================================================

    def get_private_key(self) -> str:
        priv, _ = self.load_or_create_keys()
        return priv

    def get_public_key(self) -> str:
        _, pub = self.load_or_create_keys()
        return pub

    def get_kid(self) -> str:
        """Get KID from JWKSRegistry."""
        if self._jwks_registry is None:
            self._jwks_registry = JWKSRegistry()
        return self._jwks_registry.public_pem_to_kid(self.get_public_key())

    def get_jwks(self) -> dict:
        """Get JWKS from JWKSRegistry."""
        if self._jwks_registry is None:
            self._jwks_registry = JWKSRegistry()
        return self._jwks_registry.build_jwks_for_pem(
            self.get_public_key(), self.get_kid()
        )
