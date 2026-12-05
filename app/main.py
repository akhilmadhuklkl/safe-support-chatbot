import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from app.chatbot import Chatbot
from app.memory import ConversationMemory
from app.models import ChatRequest, ChatResponse
from app.observability import Metrics, configure_logging, new_request_id

app = FastAPI(
    title="Safe Support Chatbot",
    description="A guarded customer-support chatbot backed by approved help-center content.",
    version="0.1.0",
)

CHATBOT = Chatbot.from_directory(Path(__file__).resolve().parents[1] / "data" / "help_articles")
MEMORY = ConversationMemory()
METRICS = Metrics()
LOGGER = configure_logging()

UI_FILE = Path(__file__).parent / "static" / "index.html"


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(UI_FILE)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
def metrics() -> dict[str, float | int]:
    return METRICS.snapshot()


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    request_id = new_request_id()
    started = time.perf_counter()
    conversation_id = request.conversation_id or "anonymous"
    history = MEMORY.get(conversation_id)
    result = CHATBOT.answer(request.message, history)
    MEMORY.add(conversation_id, "user", request.message)
    MEMORY.add(conversation_id, "assistant", result["answer"])
    latency_ms = (time.perf_counter() - started) * 1000
    METRICS.record_chat(result, latency_ms)
    LOGGER.info("chat_completed", extra={"event": "chat_completed", "details": {
        "request_id": request_id,
        "confidence": result["confidence"],
        "handoff": result["should_handoff"],
        "handoff_reason": result["handoff_reason"],
        "source_count": len(result["sources"]),
        "latency_ms": round(latency_ms, 2),
    }})
    return ChatResponse(request_id=request_id, **result)
