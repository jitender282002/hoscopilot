"""
Query Logger - Query History and Analytics

Logs chatbot queries for history and analytics purposes.
"""

import json
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging
from app.infrastructure.cache.redis_cache_service import RedisCacheService

logger = logging.getLogger(__name__)


class QueryLogger:
    """
    Logs chatbot queries to Redis for history and analytics.
    
    Uses Redis sorted sets with timestamp as score for time-based queries.
    """
    
    # Key patterns
    HISTORY_KEY_PREFIX = "chatbot:history"
    STATS_KEY = "chatbot:stats"
    
    # Maximum history entries to keep per day
    MAX_ENTRIES_PER_DAY = 1000
    
    def __init__(self, redis_service: RedisCacheService):
        """
        Initialize query logger.
        
        Args:
            redis_service: Redis cache service instance
        """
        self.redis = redis_service
    
    def _get_history_key(self, date: Optional[datetime] = None) -> str:
        """Get history key for a specific date."""
        if date is None:
            date = datetime.now()
        date_str = date.strftime("%Y-%m-%d")
        return f"{self.HISTORY_KEY_PREFIX}:{date_str}"
    
    async def log_query(
        self,
        user_query: str,
        generated_sql: Optional[str],
        success: bool,
        execution_time_ms: float,
        result_count: Optional[int] = None,
        error: Optional[str] = None,
        chat_id: Optional[str] = None,
        query_id: Optional[str] = None,
        response_text: Optional[str] = None
    ):
        """
        Log a query execution using a pipeline for efficiency.
        """
        try:
            timestamp = time.time()
            entry = {
                "timestamp": timestamp,
                "user_query": user_query,
                "generated_sql": generated_sql,
                "success": success,
                "execution_time_ms": execution_time_ms,
                "result_count": result_count,
                "error": error,
                "chat_id": chat_id,
                "query_id": query_id,
                "response_text": response_text
            }
            
            history_key = self._get_history_key()
            entry_json = json.dumps(entry)
            
            if hasattr(self.redis, 'redis_client') and self.redis.redis_client:
                async with self.redis.redis_client.pipeline(transaction=True) as pipe:
                    # Add to history
                    pipe.zadd(history_key, {entry_json: timestamp})
                    # Trim history
                    pipe.zremrangebyrank(history_key, 0, -(self.MAX_ENTRIES_PER_DAY + 1))
                    # Set TTL
                    pipe.expire(history_key, 30 * 24 * 3600)
                    
                    # Update stats
                    pipe.hincrby(self.STATS_KEY, "total_queries", 1)
                    if success:
                        pipe.hincrby(self.STATS_KEY, "successful_queries", 1)
                    else:
                        pipe.hincrby(self.STATS_KEY, "failed_queries", 1)
                    
                    await pipe.execute()
                
                logger.info(f"Logged query: success={success}, time={execution_time_ms}ms (pipelined)")
            else:
                logger.warning("Redis client not available for query logging")
                
        except Exception as e:
            logger.error(f"Error logging query: {e}")

    # _update_stats is now integrated into log_query with pipeline, 
    # but keeping it for other potential uses if any.
    async def _update_stats(self, success: bool, pipe=None):
        """Update query statistics."""
        try:
            client = pipe if pipe is not None else (self.redis.redis_client if hasattr(self.redis, 'redis_client') else None)
            if client:
                await client.hincrby(self.STATS_KEY, "total_queries", 1)
                if success:
                    await client.hincrby(self.STATS_KEY, "successful_queries", 1)
                else:
                    await client.hincrby(self.STATS_KEY, "failed_queries", 1)
        except Exception as e:
            logger.error(f"Error updating stats: {e}")
    
    async def get_recent_queries(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent queries.
        
        Args:
            limit: Maximum number of queries to return
        """
        try:
            if not hasattr(self.redis, 'redis_client') or not self.redis.redis_client:
                return []
            
            history_key = self._get_history_key()
            
            # Get most recent entries from sorted set
            entries = await self.redis.redis_client.zrevrange(history_key, 0, limit - 1)
            
            queries = []
            for entry_json in entries:
                try:
                    query = json.loads(entry_json)
                    # Convert timestamp to readable format
                    query['timestamp_readable'] = datetime.fromtimestamp(query['timestamp']).isoformat()
                    if 'generated_sql' in query:
                        del query['generated_sql']
                    queries.append(query)
                except json.JSONDecodeError:
                    continue
            
            return queries
            
        except Exception as e:
            logger.error(f"Error getting recent queries: {e}")
            return []
    
    async def get_queries_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get queries within a date range.
        
        Args:
            start_date: Start date
            end_date: End date
            limit: Maximum number of queries
        """
        try:
            if not hasattr(self.redis, 'redis_client') or not self.redis.redis_client:
                return []
            
            all_queries = []
            current_date = start_date
            
            while current_date <= end_date:
                history_key = self._get_history_key(current_date)
                
                # Get entries for this day
                start_ts = current_date.timestamp()
                end_ts = (current_date + timedelta(days=1)).timestamp()
                
                entries = await self.redis.redis_client.zrangebyscore(
                    history_key,
                    start_ts,
                    end_ts
                )
                
                for entry_json in entries:
                    try:
                        query = json.loads(entry_json)
                        query['timestamp_readable'] = datetime.fromtimestamp(query['timestamp']).isoformat()
                        if 'generated_sql' in query:
                            del query['generated_sql']
                        all_queries.append(query)
                    except json.JSONDecodeError:
                        continue
                
                current_date += timedelta(days=1)
            
            # Sort by timestamp descending and limit
            all_queries.sort(key=lambda x: x['timestamp'], reverse=True)
            return all_queries[:limit]
            
        except Exception as e:
            logger.error(f"Error getting queries by date range: {e}")
            return []
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get query statistics."""
        try:
            if not hasattr(self.redis, 'redis_client') or not self.redis.redis_client:
                return {}
            
            stats = await self.redis.redis_client.hgetall(self.STATS_KEY)
            
            # Convert bytes to int
            result = {}
            for key, value in stats.items():
                key_str = key.decode() if isinstance(key, bytes) else key
                value_int = int(value.decode() if isinstance(value, bytes) else value)
                result[key_str] = value_int
            
            # Calculate success rate
            total = result.get('total_queries', 0)
            successful = result.get('successful_queries', 0)
            
            if total > 0:
                result['success_rate'] = round((successful / total) * 100, 2)
            else:
                result['success_rate'] = 0
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {}
    
    async def clear_history(self):
        """Clear all query history."""
        try:
            if not hasattr(self.redis, 'redis_client') or not self.redis.redis_client:
                return
            
            # Delete history keys (last 30 days)
            for i in range(30):
                date = datetime.now() - timedelta(days=i)
                history_key = self._get_history_key(date)
                await self.redis.redis_client.delete(history_key)
            
            # Reset stats
            await self.redis.redis_client.delete(self.STATS_KEY)
            
            logger.info("Cleared all query history")
            
        except Exception as e:
            logger.error(f"Error clearing history: {e}")
