import asyncio
import os
import sys
from uuid import uuid4

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.bot.chatbot_service import get_chatbot_service_instance
from app.core.config import get_settings

async def test_forecast_flow():
    settings = get_settings()
    
    # Get instance with mock or actual settings
    # We'll try to use the actual ones if available in env
    service = await get_chatbot_service_instance(
        db_url=os.getenv("DATABASE_URL"),
        nvidia_api_key=os.getenv("NVIDIA_API_KEY") or os.getenv("NVIDIA_NIM_KEY")
    )
    
    print("--- Testing Forecast Intent ---")
    query = "Forecast the revenue for the next 30 days"
    response = await service.process_query(query)
    
    print(f"Query: {query}")
    if "is_forecast" in response and response["is_forecast"]:
        print("SUCCESS: Detected forecast intent")
        print(f"Response Text: {response.get('response_text')}")
        print(f"Forecast Results: {response.get('forecast_results')}")
    else:
        print("FAILED: Did not detect forecast intent")
        print(f"Response: {response}")

    print("\n--- Testing Standard Query Intent ---")
    query = "Show me all appointments"
    response = await service.process_query(query)
    
    print(f"Query: {query}")
    if "is_forecast" in response and response["is_forecast"]:
        print("FAILED: Incorrectly detected forecast intent")
    else:
        print("SUCCESS: Detected standard query intent")
        if "generated_sql" in response:
            print(f"Generated SQL: {response['generated_sql']}")
        else:
            print(f"Response Text: {response.get('response_text')}")

if __name__ == "__main__":
    if not os.getenv("NVIDIA_API_KEY") and not os.getenv("NVIDIA_NIM_KEY"):
        print("Error: NVIDIA_API_KEY or NVIDIA_NIM_KEY must be set to run this test.")
        sys.exit(1)
        
    asyncio.run(test_forecast_flow())
