import asyncio
from typing import Optional

import typer
from loguru import logger
from sqlalchemy import select

from app.bootstrap.application import ApplicationContainer
from app.core.config import get_settings
from app.domain.enums import AdminRoleEnum
from app.infrastructure.db.models.admin_user import AdminUserModel

superadmincli = typer.Typer(help="Superadmin management")

_container: Optional[ApplicationContainer] = None


def get_container() -> ApplicationContainer:
    """Get or initialize the DI container."""
    global _container
    if _container is None:
        _container = ApplicationContainer()
        _container.wire(
            modules=[
                "app.bootstrap.cli.superadmin",
            ]
        )
    return _container


async def _check_superadmin_exists(container: ApplicationContainer) -> Optional[bool]:
    """Check if a superadmin already exists in the database."""
    try:
        async for session in container.db_session_factory()():
            from sqlalchemy import exists

            stmt = select(
                exists().where(
                    AdminUserModel.role == AdminRoleEnum.SUPERADMIN,
                    AdminUserModel.deleted_at.is_(None),
                )
            )
            result = await session.execute(stmt)
            return result.scalar()
    except Exception as e:
        logger.error(f"Error checking for existing superadmin: {e}")
        return False


def _validate_inputs(
    email: str | None, username: str | None, password: str | None
) -> Optional[bool]:
    """Validate the email, username and password inputs."""
    if not email or not username or not password:
        logger.error("Email, username and password cannot be empty.")
        return False
    if "@" not in email:
        logger.error("Invalid email format.")
        return False
    return True


async def _create_superadmin(
    email: str,
    username: str,
    password: str,
) -> None:
    """Internal async function to create superadmin."""
    container = get_container()
    if await _check_superadmin_exists(container):
        logger.error("Superadmin already exists. Cannot create another.")
        return

    try:
        # Use the proper HashedPassword value object
        from app.domain.shared.value_objects.hashed_password import HashedPassword

        hashed_password = HashedPassword.create(password)

        async for session in container.db_session_factory()():
            # Check for duplicate email/username
            from sqlalchemy import exists

            email_exists_stmt = select(
                exists().where(
                    AdminUserModel.email == email,
                    AdminUserModel.deleted_at.is_(None),
                )
            )
            username_exists_stmt = select(
                exists().where(
                    AdminUserModel.username == username,
                    AdminUserModel.deleted_at.is_(None),
                )
            )
            email_exists = (await session.execute(email_exists_stmt)).scalar()
            username_exists = (await session.execute(username_exists_stmt)).scalar()
            if email_exists:
                logger.error(f"Email already in use: {email}")
                return
            if username_exists:
                logger.error(f"Username already in use: {username}")
                return

            superadmin = AdminUserModel(
                email=email,
                username=username,
                password=hashed_password.value,  # Use .value instead of str()
                role=AdminRoleEnum.SUPERADMIN,
            )
            session.add(superadmin)
            await session.commit()
            logger.info(f"Superadmin created successfully: {username} <{email}>")
    except Exception as e:
        logger.error(f"Error creating superadmin: {e}")
        raise


@superadmincli.command(name="status")
def check_superadmin_status_cmd():
    """Check if superadmin exists and show status."""
    container = get_container()
    try:
        exists = asyncio.run(_check_superadmin_exists(container))
        if exists:
            typer.echo("✅ Superadmin exists in the system")
            typer.echo("   - Superadmin creation is disabled for security")
            typer.echo("   - Use the existing superadmin credentials")
        else:
            typer.echo("❌ No superadmin found in the system")
            if get_settings().ALLOW_SUPERADMIN_CREATION:
                typer.echo("   - Superadmin creation is enabled")
                typer.echo("   - Run: uv run acuron superadmin create")
            else:
                typer.echo("   - Superadmin creation is disabled")
                typer.echo("   - Set ALLOW_SUPERADMIN_CREATION=true to enable")
        return  # Successful completion
    except Exception as e:
        logger.error(f"Error checking superadmin status: {e}", exc_info=True)
        typer.echo(f"❌ Error checking status: {e}", err=True)
        raise typer.Exit(1) from e


@superadmincli.command(name="create")
def create_superadmin_cmd(
    email: str = typer.Option(None, "--email", "-e", help="Email"),
    username: str = typer.Option(None, "--username", "-u", help="Username"),
    password: str = typer.Option(None, "--password", "-p", help="Password"),
):
    """Create first superadmin (one-time use)."""
    if not get_settings().ALLOW_SUPERADMIN_CREATION:
        typer.echo("❌ Superadmin creation is disabled in configuration", err=True)
        raise typer.Exit(1)

    if not email:
        email = typer.prompt("Email")
    if not username:
        username = typer.prompt("Username")
    if not password:
        password = typer.prompt("Password", hide_input=True)

    try:
        if _validate_inputs(email, username, password):
            asyncio.run(
                _create_superadmin(
                    email=email,
                    username=username,
                    password=password,
                )
            )
            typer.echo("✅ Superadmin created successfully!")
            typer.echo(f"   Email: {email}")
            typer.echo(f"   Username: {username}")
            typer.echo("   - You can now use this account to access the admin panel")
            return  # Successful completion
        else:
            raise typer.Exit(1)
    except typer.Exit:
        # Re-raise typer.Exit exceptions
        raise
    except Exception as e:
        logger.error(f"Superadmin creation failed: {e}", exc_info=True)
        typer.echo(f"❌ Superadmin creation failed: {e}", err=True)
        raise typer.Exit(1) from e


def main():
    container = ApplicationContainer()
    container.wire(modules=[__name__])

    try:
        asyncio.run(superadmincli())
    except Exception as e:
        typer.echo(f"Error: {str(e)}", err=True)
        raise typer.Exit(1) from e


if __name__ == "__main__":
    main()
