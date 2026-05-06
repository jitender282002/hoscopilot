from typing import Optional

import typer
import uvicorn
from loguru import logger

from app.core.config import get_settings

app_runner_cli = typer.Typer(help="Run application services")

# Cache settings at module level to avoid repeated calls
_settings = get_settings()


@app_runner_cli.command("application")
def run_app(
    host: str = typer.Option(_settings.HOST, help="Host to bind the server to"),
    port: int = typer.Option(_settings.PORT, help="Port to bind the server to"),
    reload: bool = typer.Option(
        _settings.RELOAD, help="Enable auto-reload for development"
    ),
    ssl_cert: Optional[str] = typer.Option(None, help="Path to SSL certificate file"),
    ssl_key: Optional[str] = typer.Option(None, help="Path to SSL private key file"),
):
    """Run FastAPI application."""
    scheme = "https" if ssl_cert and ssl_key else "http"
    logger.info(f"Starting application on {scheme}://{host}:{port}")

    uvicorn_kwargs = {
        "app": "app.main:app",  # ← Fixed: was "application.main:application"
        "host": host,
        "port": port,
        "reload": reload,
        "log_level": "info",
    }

    if ssl_cert and ssl_key:
        uvicorn_kwargs["ssl_certfile"] = ssl_cert
        uvicorn_kwargs["ssl_keyfile"] = ssl_key

    uvicorn.run(**uvicorn_kwargs)
