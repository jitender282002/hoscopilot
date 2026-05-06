"""
Cache Manager - Redis Caching for Chatbot

Manages caching of schema, SQL queries, and query results.
"""

import hashlib
import json
from typing import Optional, Any, List
import logging
from app.infrastructure.cache.redis_cache_service import RedisCacheService

logger = logging.getLogger(__name__)


class ChatbotCacheManager:
    """
    Manages caching for chatbot queries using Redis.
    
    Cache Types:
    - Schema cache: Database schema (refreshable)
    - SQL cache: User query -> Generated SQL mapping
    - Result cache: SQL query -> Query results mapping
    """
    
    # Cache key prefixes
    SCHEMA_KEY = "chatbot:schema"
    SQL_KEY_PREFIX = "chatbot:sql"
    RESULT_KEY_PREFIX = "chatbot:result"
    
    # Default TTLs (in seconds)
    SCHEMA_TTL = 3600  # 1 hour
    SQL_TTL = 1800  # 30 minutes
    RESULT_TTL = 900  # 15 minutes
    
    def __init__(self, redis_service: RedisCacheService):
        """
        Initialize cache manager.
        
        Args:
            redis_service: Redis cache service instance
        """
        self.redis = redis_service
    
    def _hash_query(self, query: str) -> str:
        """Generate hash for a query string."""
        return hashlib.sha256(query.strip().lower().encode()).hexdigest()[:16]
    
    # Schema caching
    
    async def get_schema(self) -> Optional[str]:
        """Get cached schema."""
        try:
            schema = await self.redis.get(self.SCHEMA_KEY)
            if schema:
                logger.info("Schema cache hit")
            else:
                logger.info("Schema cache miss")
            return schema
        except Exception as e:
            logger.error(f"Error getting cached schema: {e}")
            return None
    
    async def set_schema(self, schema: str, ttl: Optional[int] = None) -> bool:
        """
        Cache schema.
        
        Args:
            schema: Schema context string
            ttl: Time to live in seconds (default: SCHEMA_TTL)
        """
        try:
            ttl = ttl or self.SCHEMA_TTL
            await self.redis.set(self.SCHEMA_KEY, schema, ttl_seconds=ttl)
            logger.info(f"Cached schema with TTL: {ttl}s")
            return True
        except Exception as e:
            logger.error(f"Error caching schema: {e}")
            return False
    
    async def clear_schema(self) -> bool:
        """Clear cached schema."""
        try:
            await self.redis.delete(self.SCHEMA_KEY)
            logger.info("Cleared schema cache")
            return True
        except Exception as e:
            logger.error(f"Error clearing schema cache: {e}")
            return False
    
    # SQL caching
    
    async def get_sql(self, user_query: str) -> Optional[str]:
        """
        Get cached SQL for a user query.
        
        Args:
            user_query: Natural language query from user
        """
        try:
            query_hash = self._hash_query(user_query)
            cache_key = f"{self.SQL_KEY_PREFIX}:{query_hash}"
            sql = await self.redis.get(cache_key)
            
            if sql:
                logger.info(f"SQL cache hit for query hash: {query_hash}")
            else:
                logger.info(f"SQL cache miss for query hash: {query_hash}")
            
            return sql
        except Exception as e:
            logger.error(f"Error getting cached SQL: {e}")
            return None
    
    async def set_sql(self, user_query: str, sql: str, ttl: Optional[int] = None) -> bool:
        """
        Cache generated SQL for a user query.
        
        Args:
            user_query: Natural language query from user
            sql: Generated SQL query
            ttl: Time to live in seconds (default: SQL_TTL)
        """
        try:
            query_hash = self._hash_query(user_query)
            cache_key = f"{self.SQL_KEY_PREFIX}:{query_hash}"
            ttl = ttl or self.SQL_TTL
            
            await self.redis.set(cache_key, sql, ttl_seconds=ttl)
            logger.info(f"Cached SQL for query hash: {query_hash}, TTL: {ttl}s")
            return True
        except Exception as e:
            logger.error(f"Error caching SQL: {e}")
            return False
    
    # Result caching
    
    async def get_result(self, sql: str) -> Optional[Any]:
        """
        Get cached result for a SQL query.
        
        Args:
            sql: SQL query
        """
        try:
            sql_hash = self._hash_query(sql)
            cache_key = f"{self.RESULT_KEY_PREFIX}:{sql_hash}"
            result = await self.redis.get(cache_key)
            
            if result:
                logger.info(f"Result cache hit for SQL hash: {sql_hash}")
                # Deserialize from JSON if it's a string
                if isinstance(result, str):
                    try:
                        return json.loads(result)
                    except json.JSONDecodeError:
                        return result
            else:
                logger.info(f"Result cache miss for SQL hash: {sql_hash}")
            
            return result
        except Exception as e:
            logger.error(f"Error getting cached result: {e}")
            return None
    
    async def set_result(self, sql: str, result: Any, ttl: Optional[int] = None) -> bool:
        """
        Cache query result.
        
        Args:
            sql: SQL query
            result: Query result (will be serialized to JSON)
            ttl: Time to live in seconds (default: RESULT_TTL)
        """
        try:
            sql_hash = self._hash_query(sql)
            cache_key = f"{self.RESULT_KEY_PREFIX}:{sql_hash}"
            ttl = ttl or self.RESULT_TTL
            
            # Serialize to JSON for complex types
            if not isinstance(result, str):
                result = json.dumps(result)
            
            await self.redis.set(cache_key, result, ttl_seconds=ttl)
            logger.info(f"Cached result for SQL hash: {sql_hash}, TTL: {ttl}s")
            return True
        except Exception as e:
            logger.error(f"Error caching result: {e}")
            return False
    
    # Bulk operations
    
    async def clear_all(self) -> bool:
        """Clear all chatbot caches."""
        try:
            # Delete schema
            await self.redis.delete(self.SCHEMA_KEY)
            
            # Delete all SQL and result caches
            await self.redis.delete_pattern(f"{self.SQL_KEY_PREFIX}:*")
            await self.redis.delete_pattern(f"{self.RESULT_KEY_PREFIX}:*")
            
            logger.info("Cleared all chatbot caches")
            return True
        except Exception as e:
            logger.error(f"Error clearing all caches: {e}")
            return False
    
    async def get_stats(self) -> dict:
        """Get cache statistics."""
        try:
            # This would require tracking hits/misses in Redis
            # For now, return basic info
            schema_exists = await self.redis.exists(self.SCHEMA_KEY)
            
            return {
                "schema_cached": schema_exists,
                "schema_ttl": await self.redis.ttl(self.SCHEMA_KEY) if schema_exists else None
            }
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {}
