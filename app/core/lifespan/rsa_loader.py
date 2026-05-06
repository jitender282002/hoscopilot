from __future__ import annotations

from app.core.types import AcuronFastAPI


async def load_rsa_keys(_app: AcuronFastAPI) -> None:
    """
    Load or generate RSA keys at startup.
    Ensures RSAKeyManager always has a valid keypair in memory.
    """

    logger = _app.state.container.logger()
    logger.info(" Loading RSA keys...")

    try:
        _app.state.rsa_key_manager.load_or_create_keys()
        logger.info(" RSA keys loaded successfully.")

    except Exception as exc:
        logger.exception("❌ Failed to load RSA keys")
        raise RuntimeError("Failed to initialize RSA keys") from exc
