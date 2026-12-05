import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.chatbot import Chatbot
from app.config import get_cors_origins
from app.memory import ConversationMemory
from app.models import ChatRequest, ChatResponse
from app.observability import Metrics, configure_logging, new_request_id
from app.privacy import redact_sensitive_data

app = FastAPI(
    title="Safe Support Chatbot",
    description="A guarded customer-support chatbot backed by approved help-center content.",
    version="0.1.0",
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'"
        )
        return response


app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

CHATBOT = Chatbot.from_directory(Path(__file__).resolve().parents[1] / "data" / "help_articles")
KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "data" / "help_articles"
MEMORY = ConversationMemory()
METRICS = Metrics()
LOGGER = configure_logging()

UI_FILE = Path(__file__).parent / "static" / "index.html"


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(UI_FILE)


@app.get("/health")
def health() -> dict[str, str | int]:
    return {"status": "ok", "service": "safe-support-chatbot"}


@app.get("/ready")
def readiness() -> dict[str, str | int]:
    article_count = len(list(KNOWLEDGE_DIR.rglob("*.md"))) if KNOWLEDGE_DIR.exists() else 0
    if article_count == 0:
        return JSONResponse(status_code=503, content={"status": "not_ready", "articles": 0})
    return {"status": "ready", "articles": article_count}


@app.get("/metrics")
def metrics() -> dict[str, float | int]:
    return METRICS.snapshot()


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    request_id = new_request_id()
    LOGGER.warning(
        "request_validation_failed",
        extra={
            "event": "request_validation_failed",
            "details": {
                "request_id": request_id,
                "path": request.url.path,
            },
        },
    )
    return JSONResponse(
        status_code=422,
        content={
            "error": "invalid_request",
            "message": "The request could not be validated.",
            "request_id": request_id,
        },
    )


@app.exception_handler(Exception)
async def internal_error(request: Request, exc: Exception) -> JSONResponse:
    request_id = new_request_id()
    LOGGER.exception(
        "internal_error",
        extra={
            "event": "internal_error",
            "details": {
                "request_id": request_id,
                "path": request.url.path,
            },
        },
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "message": "The service could not complete the request.",
            "request_id": request_id,
        },
    )


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    request_id = new_request_id()
    started = time.perf_counter()
    conversation_id = request.conversation_id or "anonymous"
    history = MEMORY.get(conversation_id)
    result = CHATBOT.answer(request.message, history)
    MEMORY.add(conversation_id, "user", redact_sensitive_data(request.message))
    MEMORY.add(conversation_id, "assistant", redact_sensitive_data(result["answer"]))
    latency_ms = (time.perf_counter() - started) * 1000
    METRICS.record_chat(result, latency_ms)
    LOGGER.info(
        "chat_completed",
        extra={
            "event": "chat_completed",
            "details": {
                "request_id": request_id,
                "confidence": result["confidence"],
                "handoff": result["should_handoff"],
                "handoff_reason": result["handoff_reason"],
                "source_count": len(result["sources"]),
                "latency_ms": round(latency_ms, 2),
            },
        },
    )
    return ChatResponse(request_id=request_id, **result)
