import asyncio
import os
import sys
from uuid import UUID

# Add the project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from app.core.config import get_settings
from app.infrastructure.cache.redis_cache_service import RedisCacheService
from app.infrastructure.persistence.redis_chat_repository import RedisChatRepository

from redis.asyncio import Redis

async def inspect():
    settings = get_settings()
    
    # Initialize Redis client
    client = Redis(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        db=settings.REDIS_DB,
        password=settings.REDIS_PASSWORD.get_secret_value() if settings.REDIS_PASSWORD else None,
        decode_responses=False # Keep bytes for keys
    )
    
    # Initialize Redis service
    redis_service = RedisCacheService(redis_client=client)
    repo = RedisChatRepository(redis_service)
    
    # Check if a chat_id was provided as an argument
    target_chat_id = sys.argv[1] if len(sys.argv) > 1 else None
    
    if target_chat_id and target_chat_id != "list":
        try:
            chat_id = UUID(target_chat_id)
            session = await repo.get_session(chat_id)
            
            if session:
                print(f"\n✅ Found Session: {chat_id}")
                print(f"   Created: {session.created_at}")
                print(f"   Messages: {len(session.messages)}")
                print("-" * 50)
                for i, msg in enumerate(session.messages):
                    print(f"   Turn {i+1} | ID: {msg.query_id}")
                    print(f"   Query: {msg.user_query}")
                    if msg.success:
                        print(f"   SQL:   {msg.generated_sql}")
                    else:
                        print(f"   Error: {msg.error}")
                    print("-" * 50)
            else:
                print(f"❌ No session found for {target_chat_id}")
        except ValueError:
            print(f"❌ Invalid UUID: {target_chat_id}")
    else:
        # Just list all session keys
        pattern = f"{repo.SESSION_KEY_PREFIX}:*"
        keys = await client.keys(pattern)
        
        print(f"\n📋 Active Chat Sessions ({len(keys)}):")
        for key in keys:
            key_str = key.decode()
            cid = key_str.replace(f"{repo.SESSION_KEY_PREFIX}:", "")
            print(f" - {cid}")
        print("\nTo see details, run: uv run python app/bot/inspect_redis.py <chat_id>")

    await client.aclose()

if __name__ == "__main__":
    asyncio.run(inspect())
