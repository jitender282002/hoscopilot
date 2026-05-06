from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.bot.chatbot_service import ChatbotService
import uvicorn

app = FastAPI(title="Acuron Chatbot", version="1.0.0")
chatbot_service = ChatbotService()

class ChatRequest(BaseModel):
    query: str

@app.post("/chat")
async def chat(request: ChatRequest):
    """
    Chat endpoint to query the database.
    """
    if not request.query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    response = await chatbot_service.process_query(request.query)
    return response

@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run("bot.main:app", host="0.0.0.0", port=8001, reload=True)
