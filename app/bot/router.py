from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
import json
import asyncio
from pydantic import BaseModel, field_validator
from typing import Optional
from uuid import UUID
from app.bot.chatbot_service import ChatbotService
from app.infrastructure.cache.redis_cache_service import RedisCacheService
from app.bootstrap.application import ApplicationContainer
from app.core.config import Settings
from dependency_injector.wiring import Provide, inject

from app.core.auth.dependencies import require_authenticated, get_current_user
from app.core.auth.models import CurrentUser

router = APIRouter(
    prefix="/bot", 
    tags=["Chatbot"],
    dependencies=[Depends(require_authenticated)]
)


class ChatRequest(BaseModel):
    query: str
    chat_id: Optional[UUID] = None
    query_id: Optional[UUID] = None
    
    @field_validator('chat_id', 'query_id', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == "":
            return None
        return v

    

class ClearCacheResponse(BaseModel):
    success: bool
    message: str


# Dependency to get Redis service
@inject
def get_redis_service(
    cache_service: RedisCacheService = Depends(Provide[ApplicationContainer.cache_service])
) -> RedisCacheService:
    """Get Redis cache service from container."""
    return cache_service


# Dependency to get ChatbotService with Redis
@inject
async def get_chatbot_service(
    redis_service: RedisCacheService = Depends(get_redis_service),
    settings: Settings = Depends(Provide[ApplicationContainer.settings_obj])
) -> ChatbotService:
    """Get ChatbotService with Redis integration."""
    from app.bot.chatbot_service import get_chatbot_service_instance
    
    return await get_chatbot_service_instance(
        db_url=settings.DATABASE_URL,
        redis_service=redis_service,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY.get_secret_value() if settings.AWS_SECRET_ACCESS_KEY else None,
        aws_region=settings.AWS_REGION,
        bedrock_model_id=settings.BEDROCK_MODEL_ID,
        nvidia_api_key=(
            settings.NVIDIA_API_KEY.get_secret_value() if settings.NVIDIA_API_KEY 
            else settings.NVIDIA_NIM_KEY.get_secret_value() if settings.NVIDIA_NIM_KEY 
            else None
        ),
        nvidia_nim_url=settings.NVIDIA_NIM_URL,
        project_id=settings.PROJECT_ID
    )


@router.post("/chat")
async def chat(
    request: ChatRequest,
    chatbot_service: ChatbotService = Depends(get_chatbot_service),
    current_user: CurrentUser = Depends(get_current_user)
):
    """
    Chat endpoint to query the database using natural language.
    
    Features:
    - Dynamic schema detection
    - Conversational history with context
    - SQL caching
    - Result caching
    - Query history logging
    - SQL injection prevention
    - PII/PHI masking
    
    Args:
        request: ChatRequest with query, optional chat_id, and optional query_id
        
    Returns:
        Response with results, chat_id, and query_id
    """
    if not request.query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    response = await chatbot_service.process_query(
        user_query=request.query,
        chat_id=request.chat_id,
        query_id=request.query_id,
        user_id=current_user.id
    )
    return response


@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    chatbot_service: ChatbotService = Depends(get_chatbot_service),
    current_user: CurrentUser = Depends(get_current_user)
):
    """
    Streaming Chat endpoint to query the database using natural language.
    """
    if not request.query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    async def event_generator():
        async for event in chatbot_service.process_query_stream(
            user_query=request.query,
            chat_id=request.chat_id,
            query_id=request.query_id,
            user_id=current_user.id
        ):
            # Format as SSE
            yield f"data: {json.dumps(event)}\n\n"
            await asyncio.sleep(0)  # force event loop flush
        
        # SSE end marker
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.get("/quick-insights")
async def get_quick_insights(
    limit: int = 5,
    chatbot_service: ChatbotService = Depends(get_chatbot_service)
):
    """
    Get data-driven "Quick Insights".
    
    Returns a list of 4-5 high-value findings based on database statistics.
    """
    insights = await chatbot_service.get_quick_insights(limit=limit)
    return {"insights": insights}


@router.post("/schema/refresh")
async def refresh_schema(
    chatbot_service: ChatbotService = Depends(get_chatbot_service)
):
    """
    Refresh the cached database schema.
    
    Use this endpoint after schema changes to update the chatbot's understanding
    of the database structure.
    """
    success = await chatbot_service.refresh_schema()
    
    if success:
        return {"success": True, "message": "Schema cache cleared successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to refresh schema")


@router.get("/chat/history/{chat_id}")
async def get_chat_history(
    chat_id: UUID,
    chatbot_service: ChatbotService = Depends(get_chatbot_service),
    current_user: CurrentUser = Depends(get_current_user)
):
    """
    Get conversation history for a specific chat session.
    
    Args:
        chat_id: UUID of the chat session
        
    Returns:
        Chat session with all messages
    """
    if not chatbot_service.chat_repository:
        raise HTTPException(
            status_code=503, 
            detail="Chat history not available (Redis not configured)"
        )
    
    session = await chatbot_service.chat_repository.get_session(chat_id)
    
    if not session:
        raise HTTPException(
            status_code=404,
            detail=f"Chat session {chat_id} not found"
        )
    
    # Security check: Ensure session belongs to current user
    if session.user_id and session.user_id != str(current_user.id):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to access this chat history"
        )
    
    return {
        "chat_id": str(session.chat_id),
        "title": session.title,
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
        "message_count": len(session.messages),
        "messages": [
            {
                "query_id": str(msg.query_id),
                "user_query": msg.user_query,
                # "generated_sql": msg.generated_sql, # EXCLUDED for confidentiality
                "response_text": msg.response_text,
                "results": msg.results, # Added per user request
                "result_count": msg.result_count,
                "execution_time_ms": msg.execution_time_ms,
                "success": msg.success,
                "error": msg.error,
                "timestamp": msg.timestamp.isoformat()
            }
            for msg in session.messages
        ]
    }


@router.get("/sessions")
async def list_user_sessions(
    chatbot_service: ChatbotService = Depends(get_chatbot_service),
    current_user: CurrentUser = Depends(get_current_user)
):
    """
    Get all chat sessions for the current user.
    """
    if not chatbot_service.chat_repository:
        raise HTTPException(status_code=503, detail="Chat history not available")
    
    sessions = await chatbot_service.get_user_sessions(str(current_user.id))
    
    return {
        "sessions": [
            {
                "chat_id": str(s.chat_id),
                "title": s.title,
                "updated_at": s.updated_at.isoformat(),
                "created_at": s.created_at.isoformat(),
                "message_count": len(s.messages)
            }
            for s in sessions
        ],
        "count": len(sessions)
    }


@router.get("/history")
async def get_query_history(
    limit: int = 10,
    chatbot_service: ChatbotService = Depends(get_chatbot_service)
):
    """
    Get recent query history.
    
    Args:
        limit: Maximum number of queries to return (default: 10, max: 100)
    """
    if limit > 100:
        limit = 100
    
    if not chatbot_service.query_logger:
        raise HTTPException(status_code=503, detail="Query history not available (Redis not configured)")
    
    history = await chatbot_service.query_logger.get_recent_queries(limit=limit)
    
    # Remove generated_sql from history items
    for item in history:
        item.pop("generated_sql", None)
    
    return {
        "queries": history,
        "count": len(history)
    }


@router.get("/history/stats")
async def get_query_stats(
    chatbot_service: ChatbotService = Depends(get_chatbot_service)
):
    """
    Get query statistics and analytics.
    
    Returns:
    - Total query count
    - Success/failure counts
    - Success rate percentage
    """
    if not chatbot_service.query_logger:
        raise HTTPException(status_code=503, detail="Query stats not available (Redis not configured)")
    
    stats = await chatbot_service.query_logger.get_stats()
    
    return stats


@router.get("/cache/stats")
async def get_cache_stats(
    chatbot_service: ChatbotService = Depends(get_chatbot_service)
):
    """
    Get cache statistics.
    
    Returns:
    - Schema cache status
    - Cache TTLs
    """
    if not chatbot_service.cache_manager:
        raise HTTPException(status_code=503, detail="Cache stats not available (Redis not configured)")
    
    stats = await chatbot_service.cache_manager.get_stats()
    
    return stats


@router.post("/cache/clear")
async def clear_cache(
    chatbot_service: ChatbotService = Depends(get_chatbot_service)
):
    """
    Clear all chatbot caches (schema, SQL, results).
    
    Use with caution - this will force regeneration of SQL for all subsequent queries.
    """
    if not chatbot_service.cache_manager:
        raise HTTPException(status_code=503, detail="Cache clearing not available (Redis not configured)")
    
    success = await chatbot_service.cache_manager.clear_all()
    
    if success:
        return ClearCacheResponse(
            success=True,
            message="All caches cleared successfully"
        )
    else:
        raise HTTPException(status_code=500, detail="Failed to clear caches")
