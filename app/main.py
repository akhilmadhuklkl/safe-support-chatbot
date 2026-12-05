from pathlib import Path

from fastapi import FastAPI

from app.chatbot import Chatbot
from app.memory import ConversationMemory
from app.models import ChatRequest, ChatResponse

app = FastAPI(
    title="Safe Support Chatbot",
    description="A guarded customer-support chatbot backed by approved help-center content.",
    version="0.1.0",
)

CHATBOT = Chatbot.from_directory(Path(__file__).resolve().parents[1] / "data" / "help_articles")
MEMORY = ConversationMemory()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id or "anonymous"
    history = MEMORY.get(conversation_id)
    result = CHATBOT.answer(request.message, history)
    MEMORY.add(conversation_id, "user", request.message)
    MEMORY.add(conversation_id, "assistant", result["answer"])
    return ChatResponse(**result)
