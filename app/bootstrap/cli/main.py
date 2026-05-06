import typer
from loguru import logger

from .app_runner import app_runner_cli
from .audit_logs import audit_cli
from .superadmin import superadmincli

acuron = typer.Typer(
    help="Acuron.AI Management CLI",
    pretty_exceptions_enable=False,
)

# Register sub-commands
acuron.add_typer(app_runner_cli, name="run")
acuron.add_typer(superadmincli, name="superadmin")
acuron.add_typer(audit_cli, name="audit")


@acuron.callback()
def main_callback():
    """Acuron CLI - Management utilities."""
    pass


if __name__ == "__main__":
    try:
        acuron()
    except KeyboardInterrupt:
        logger.warning("CLI interrupted by user")
        raise typer.Exit(130)
    except Exception as e:
        logger.error(f"CLI error: {e}", exc_info=True)
        raise typer.Exit(1)
