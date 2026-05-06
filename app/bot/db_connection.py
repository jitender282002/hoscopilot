from app.infrastructure.db.session import get_db_session
from app.infrastructure.db.engine import get_engine
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

async def get_db() -> AsyncSession:
    """
    Dependency to get a database session.
    """
    async for session in get_db_session():
        yield session

async def execute_sql_query(query: str, params: dict = None):
    """
    Executes a raw SQL query and returns the results.
    """
    engine = get_engine()
    async with engine.connect() as conn:
        result = await conn.execute(text(query), params or {})
        keys = result.keys()
        return [dict(zip(keys, row)) for row in result.fetchall()]
