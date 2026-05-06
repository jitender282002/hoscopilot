from __future__ import annotations

from app.core.types import AcuronFastAPI


async def load_jwks(_app: AcuronFastAPI) -> None:
    """
    Load JWKS at startup.
    Ensures JWKS service is available for token verification.
    """

    logger = _app.state.container.logger()
    logger.info(" Loading jwks...")

    try:
        _app.state.jwks = _app.state.jwks_service.export_public_jwks()
        logger.info(" JWKS loaded successfully.")

    except Exception as exc:
        logger.exception("❌ Failed to load jwks")
        raise RuntimeError("Failed to initialize jwks") from exc
