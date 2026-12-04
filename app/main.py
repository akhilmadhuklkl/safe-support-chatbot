from fastapi import FastAPI

from app.models import ChatRequest, ChatResponse

app = FastAPI(
    title="Safe Support Chatbot",
    description="A guarded customer-support chatbot backed by approved help-center content.",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    return ChatResponse(
        answer="The chatbot knowledge base is not connected yet. Please try again after setup is complete.",
        confidence=0.0,
        should_handoff=True,
        handoff_reason="knowledge_base_not_ready",
    )
