"""
Redis-based repository for chatbot conversation history.

This module provides persistence for chat sessions using Redis as the storage backend.
"""
from __future__ import annotations

import logging
from typing import Optional
from uuid import UUID

from app.domain.chatbot.types import ChatSession, ChatMessage
from app.infrastructure.cache.redis_cache_service import RedisCacheService

logger = logging.getLogger(__name__)


class RedisChatRepository:
    """
    Repository for managing chat sessions in Redis.
    
    Key Schema:
        chatbot:session:{chat_id} -> JSON serialized ChatSession
    
    Features:
        - Session creation and retrieval
        - Message addition and updates
        - TTL management (sessions expire after inactivity)
    """
    
    # Key prefix for chat sessions
    SESSION_KEY_PREFIX = "chatbot:session"
    
    # Default TTL for sessions (7 days in seconds)
    DEFAULT_SESSION_TTL = 7 * 24 * 3600
    
    def __init__(self, redis_service: RedisCacheService):
        """
        Initialize the repository.
        
        Args:
            redis_service: Redis cache service instance
        """
        self.redis = redis_service
    
    def _get_session_key(self, chat_id: UUID) -> str:
        """Build Redis key for a chat session."""
        return f"{self.SESSION_KEY_PREFIX}:{str(chat_id)}"
    
    def _get_user_sessions_key(self, user_id: str) -> str:
        """Build Redis key for a user's session index."""
        return f"chatbot:user:{user_id}:sessions"
    
    async def get_session(self, chat_id: UUID) -> Optional[ChatSession]:
        """
        Retrieve a chat session by ID.
        
        Args:
            chat_id: Unique session identifier
            
        Returns:
            ChatSession if found, None otherwise
        """
        try:
            key = self._get_session_key(chat_id)
            session_data = await self.redis.get(key)
            
            if session_data:
                # Deserialize from dict to ChatSession
                return ChatSession(**session_data)
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving session {chat_id}: {e}")
            return None
    
    async def save_session(
        self, 
        session: ChatSession, 
        ttl_seconds: Optional[int] = None
    ) -> bool:
        """
        Save or update a chat session and its index.
        
        Args:
            session: ChatSession to save
            ttl_seconds: Time-to-live in seconds (default: 7 days)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            key = self._get_session_key(session.chat_id)
            ttl = ttl_seconds or self.DEFAULT_SESSION_TTL
            
            # Serialize to dict (Pydantic's dict() method)
            session_data = session.dict()
            
            success = await self.redis.set(key, session_data, ttl_seconds=ttl)
            
            if success:
                # Index the session under the user if user_id is present
                if session.user_id:
                    user_key = self._get_user_sessions_key(session.user_id)
                    # sadd is a set operation, ensures uniqueness
                    await self.redis.redis_client.sadd(user_key, str(session.chat_id))
                    # Set expiry on the index key as well, matching session TTL roughly
                    await self.redis.redis_client.expire(user_key, ttl)
                
                logger.debug(f"Saved session {session.chat_id} with {len(session.messages)} messages")
            
            return success
            
        except Exception as e:
            logger.error(f"Error saving session {session.chat_id}: {e}")
            return False
    
    async def create_session(
        self, 
        chat_id: Optional[UUID] = None, 
        user_id: Optional[str] = None,
        title: Optional[str] = None
    ) -> ChatSession:
        """
        Create a new chat session.
        
        Args:
            chat_id: Optional custom chat ID (generated if not provided)
            user_id: Optional user ID to associate with the session
            title: Optional title for the session
            
        Returns:
            New ChatSession instance
        """
        session_kwargs = {}
        if chat_id: session_kwargs["chat_id"] = chat_id
        if user_id: session_kwargs["user_id"] = user_id
        if title: session_kwargs["title"] = title
        
        session = ChatSession(**session_kwargs)
        await self.save_session(session)
        logger.info(f"Created new session {session.chat_id} for user {user_id}")
        return session

    async def get_user_sessions(self, user_id: str) -> List[ChatSession]:
        """
        Retrieve all chat sessions for a specific user.
        
        Args:
            user_id: Unique user identifier
            
        Returns:
            List of ChatSession objects sorted by updated_at desc
        """
        try:
            user_key = self._get_user_sessions_key(user_id)
            chat_ids = await self.redis.redis_client.smembers(user_key)
            
            sessions = []
            for chat_id_str in chat_ids:
                try:
                    chat_id = UUID(chat_id_str)
                    session = await self.get_session(chat_id)
                    if session:
                        sessions.append(session)
                    else:
                        # Clean up stale index if session is gone
                        await self.redis.redis_client.srem(user_key, chat_id_str)
                except ValueError:
                    continue
            
            # Sort by updated_at descending
            sessions.sort(key=lambda x: x.updated_at, reverse=True)
            return sessions
            
        except Exception as e:
            logger.error(f"Error retrieving sessions for user {user_id}: {e}")
            return []
    
    async def add_message(
        self, 
        chat_id: UUID, 
        message: ChatMessage
    ) -> Optional[ChatSession]:
        """
        Add a message to an existing session.
        
        Args:
            chat_id: Session identifier
            message: Message to add
            
        Returns:
            Updated ChatSession if successful, None otherwise
        """
        try:
            session = await self.get_session(chat_id)
            
            if not session:
                logger.warning(f"Session {chat_id} not found, creating new session")
                session = ChatSession(chat_id=chat_id)
            
            session.add_message(message)
            
            if await self.save_session(session):
                return session
            
            return None
            
        except Exception as e:
            logger.error(f"Error adding message to session {chat_id}: {e}")
            return None
    
    async def update_message(
        self, 
        chat_id: UUID, 
        query_id: UUID, 
        updated_message: ChatMessage
    ) -> Optional[ChatSession]:
        """
        Update an existing message in a session.
        
        Args:
            chat_id: Session identifier
            query_id: Message identifier to update
            updated_message: New message data
            
        Returns:
            Updated ChatSession if successful, None otherwise
        """
        try:
            session = await self.get_session(chat_id)
            
            if not session:
                logger.error(f"Session {chat_id} not found")
                return None
            
            if session.update_message(query_id, updated_message):
                if await self.save_session(session):
                    logger.info(f"Updated message {query_id} in session {chat_id}")
                    return session
            else:
                logger.warning(f"Message {query_id} not found in session {chat_id}")
            
            return None
            
        except Exception as e:
            logger.error(f"Error updating message {query_id} in session {chat_id}: {e}")
            return None
    
    async def delete_session(self, chat_id: UUID) -> bool:
        """
        Delete a chat session and its index.
        
        Args:
            chat_id: Session identifier
            
        Returns:
            True if successful, False otherwise
        """
        try:
            session = await self.get_session(chat_id)
            key = self._get_session_key(chat_id)
            success = await self.redis.delete(key)
            
            if success:
                logger.info(f"Deleted session {chat_id}")
                # Also remove from user index if possible
                if session and session.user_id:
                    user_key = self._get_user_sessions_key(session.user_id)
                    await self.redis.redis_client.srem(user_key, str(chat_id))
            
            return success
            
        except Exception as e:
            logger.error(f"Error deleting session {chat_id}: {e}")
            return False
    
    async def extend_session_ttl(
        self, 
        chat_id: UUID, 
        ttl_seconds: Optional[int] = None
    ) -> bool:
        """
        Extend the TTL of an existing session.
        
        Args:
            chat_id: Session identifier
            ttl_seconds: New TTL in seconds (default: 7 days)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            key = self._get_session_key(chat_id)
            ttl = ttl_seconds or self.DEFAULT_SESSION_TTL
            
            success = await self.redis.expire(key, ttl)
            
            if success:
                logger.debug(f"Extended TTL for session {chat_id} to {ttl}s")
            
            return success
            
        except Exception as e:
            logger.error(f"Error extending TTL for session {chat_id}: {e}")
            return False
