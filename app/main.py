import time
from pathlib import Path

import json
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.chatbot import Chatbot
from app.auth import create_token, verify_token
from app.config import get_cors_origins, get_settings
from app.memory import ConversationMemory
from app.models import ArticleRequest, ChatRequest, ChatResponse, FeedbackRequest, LoginRequest
from app.observability import Metrics, configure_logging, new_request_id
from app.privacy import redact_sensitive_data
from app.storage import AppStorage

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
STORAGE = AppStorage(Path(get_settings().database_path))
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
    return {**METRICS.snapshot(), "conversations": STORAGE.conversation_count()}


@app.post("/auth/login")
def login(request: LoginRequest) -> dict[str, str]:
    settings = get_settings()
    if not (request.username == settings.admin_username and
            hmac_compare(request.password, settings.admin_password)):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"access_token": create_token(request.username, settings.auth_secret), "token_type": "bearer"}


def hmac_compare(left: str, right: str) -> bool:
    import hmac
    return hmac.compare_digest(left, right)


def require_admin(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Admin authentication required")
    username = verify_token(authorization[7:].strip(), get_settings().auth_secret)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return username


@app.post("/feedback", status_code=201)
def feedback(request: FeedbackRequest) -> dict[str, str]:
    STORAGE.add_feedback(request.request_id, request.rating, redact_sensitive_data(request.comment or ""))
    return {"status": "recorded"}


@app.get("/admin/articles", dependencies=[Depends(require_admin)])
def list_articles() -> list[dict[str, str]]:
    articles = []
    for path in sorted(KNOWLEDGE_DIR.rglob("*.md")):
        articles.append({"slug": path.stem, "path": path.name, "content": path.read_text(encoding="utf-8")})
    return articles


@app.post("/admin/articles", status_code=201, dependencies=[Depends(require_admin)])
def create_article(request: ArticleRequest) -> dict[str, str]:
    slug = "-".join(request.title.lower().split())
    path = KNOWLEDGE_DIR / f"{slug}.md"
    path.write_text(f"---\ntitle: {request.title}\ncategory: {request.category}\nurl: {request.url or ''}\n---\n\n{request.content}\n", encoding="utf-8")
    return {"slug": slug, "status": "created"}


@app.put("/admin/articles/{slug}", dependencies=[Depends(require_admin)])
def update_article(slug: str, request: ArticleRequest) -> dict[str, str]:
    path = KNOWLEDGE_DIR / f"{slug}.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Article not found")
    path.write_text(f"---\ntitle: {request.title}\ncategory: {request.category}\nurl: {request.url or ''}\n---\n\n{request.content}\n", encoding="utf-8")
    global CHATBOT
    CHATBOT = Chatbot.from_directory(KNOWLEDGE_DIR)
    return {"slug": slug, "status": "updated"}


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
    history = [type("Message", (), item)() for item in STORAGE.get_messages(conversation_id)] or MEMORY.get(conversation_id)
    result = CHATBOT.answer(request.message, history)
    MEMORY.add(conversation_id, "user", redact_sensitive_data(request.message))
    MEMORY.add(conversation_id, "assistant", redact_sensitive_data(result["answer"]))
    STORAGE.add_message(conversation_id, "user", redact_sensitive_data(request.message))
    STORAGE.add_message(conversation_id, "assistant", redact_sensitive_data(result["answer"]))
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


@app.post("/chat/stream")
def chat_stream(request: ChatRequest):
    response = chat(request)
    payload = json.dumps(response.model_dump())
    def events():
        for index in range(0, len(payload), 80):
            yield f"data: {payload[index:index + 80]}\n\n"
        yield "data: [DONE]\n\n"
    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
