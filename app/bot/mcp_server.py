import logging
import os
import json
from typing import Any, Dict, List, Union
import psycopg
from mcp.server.fastmcp import FastMCP

from psycopg_pool import ConnectionPool

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp-postgres-python")

# Initialize FastMCP server
mcp = FastMCP("Postgres Server")

# Global pool variable
_pool = None

def get_pool():
    """Get or initialize the connection pool."""
    global _pool
    if _pool is None:
        db_url = os.getenv("DATABASE_URL")
        if not db_url:
            raise ValueError("DATABASE_URL environment variable is not set")
        
        if db_url.startswith("postgresql+psycopg://"):
            db_url = db_url.replace("postgresql+psycopg://", "postgresql://", 1)
            
        logger.info("Initializing database connection pool")
        _pool = ConnectionPool(db_url, min_size=1, max_size=10)
    return _pool

@mcp.tool()
def query(sql: str) -> str:
    """
    Execute a SQL query against the Postgres database.
    
    Args:
        sql: The SQL query to execute.
    """
    logger.info(f"Executing SQL: {sql}")
    
    try:
        pool = get_pool()
        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                
                # If it's a SELECT query, return the results as JSON
                if cur.description:
                    columns = [desc[0] for desc in cur.description]
                    return json.dumps([
                        dict(zip(columns, row))
                        for row in cur.fetchall()
                    ], default=str)
                else:
                    # For non-SELECT queries, the connection handles commit via the context manager
                    return json.dumps({"affected_rows": cur.rowcount})
                    
    except Exception as e:
        logger.error(f"Error executing SQL: {e}")
        return json.dumps({"error": str(e)})
                    
    except Exception as e:
        logger.error(f"Error executing SQL: {e}")
        return json.dumps({"error": str(e)})

if __name__ == "__main__":
    # When run directly, start the stdio server
    mcp.run()
