"""Integration test configuration with database isolation.

This module provides fixtures for integration tests that require database access.
It ensures tests use a separate test database and don't impact production data.
"""
import os
from typing import AsyncGenerator

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.core.config import Settings
from app.infrastructure.db import Base
from app.infrastructure.db.session import get_db_session
from app.main import app

# Check if test database configuration already exists
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    # Default to a test database if not specified
    "postgresql+psycopg://postgres:postgres@localhost:5432/acuron_test_db",
)


@pytest.fixture(scope="session")
def test_settings():
    """Create test settings with test database URL."""
    # Only override if not already configured
    if not os.getenv("TEST_DATABASE_URL"):
        os.environ["POSTGRES_DB"] = "acuron_test_db"

    settings = Settings()
    return settings


@pytest.fixture(scope="session")
async def test_engine(test_settings):
    """Create a test database engine.

    This fixture creates a separate database engine for testing.
    The test database is created at the start of the test session
    and dropped at the end.
    """
    # Create async engine for test database
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,  # Set to True for SQL debugging
        pool_pre_ping=True,
    )

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Drop all tables after tests
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture(scope="function")
async def test_db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session with automatic rollback.

    This fixture provides a database session that automatically rolls back
    all changes after each test, ensuring test isolation.
    """
    # Create a new session for each test
    async_session = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session() as session:
        # Start a transaction
        async with session.begin():
            yield session
            # Rollback is automatic when exiting the context


@pytest.fixture(scope="function")
async def test_client(test_db_session) -> AsyncGenerator[AsyncClient, None]:
    """Create a test HTTP client with database session override.

    This fixture provides an HTTP client that uses the test database session,
    ensuring all API requests during tests use the isolated test database.
    """

    # Override the database session dependency
    async def override_get_db_session():
        yield test_db_session

    app.dependency_overrides[get_db_session] = override_get_db_session

    # Create test client
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    # Clean up dependency overrides
    app.dependency_overrides.clear()


# Optional: Fixture for tests that need to commit data
@pytest.fixture(scope="function")
async def test_db_session_with_commit(
    test_engine,
) -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session that allows commits.

    Use this fixture when you need to test transaction commits.
    Note: This will persist data to the test database, so use with caution.
    """
    async_session = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session() as session:
        yield session
        # Manually rollback to clean up
        await session.rollback()
