import os
import sys
from logging.config import fileConfig

from alembic import context
from alembic.autogenerate import render_python_code
from sqlalchemy import create_engine, pool, text

# Load environment variables from .env file
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    # dotenv might not be installed in production envs where env vars are set directly
    print("Note: python-dotenv not found, assuming environment variables are set.")

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../"))
sys.path.insert(0, project_root)

# Import all models to ensure they are registered with Base.metadata
from app.infrastructure.db.models.base import Base

import socket

# Get database URL from environment or alembic.ini
DATABASE_URL = os.getenv("DATABASE_URL") or context.config.get_main_option(
    "sqlalchemy.url"
)

# Expand environment variables in DATABASE_URL
if DATABASE_URL and "${" in DATABASE_URL:
    DATABASE_URL = os.path.expandvars(DATABASE_URL)

if not DATABASE_URL:
    raise ValueError("No DATABASE_URL found in environment or alembic.ini")

# Handle local execution where 'postgres' hostname might not be resolvable
if "postgres" in DATABASE_URL:
    try:
        socket.gethostbyname("postgres")
    except socket.gaierror:
        # Cannot resolve 'postgres', assume running locally and switch to localhost
        DATABASE_URL = DATABASE_URL.replace("@postgres", "@localhost")
        print(
            "Note: Could not resolve 'postgres', switching to 'localhost' for connection."
        )

# Configure Alembic
config = context.config
config.set_main_option("sqlalchemy.url", DATABASE_URL)

# Set up logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set target metadata for migrations
target_metadata = Base.metadata


def server_default_renderer(type_, default, autogen_context):
    # If default is SQL text (e.g. uuid_generate_v7())
    if isinstance(default, text):
        return default.text  # Tell Alembic to keep the SQL as-is

    return render_python_code(default, autogen_context)


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = create_engine(
        DATABASE_URL,
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
            include_schemas=True,
            render_as_batch=True,
            server_default=server_default_renderer,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
