from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = Field(default=None, max_length=100)


class Source(BaseModel):
    title: str
    url: str | None = None


class ChatResponse(BaseModel):
    request_id: str | None = None
    answer: str
    sources: list[Source] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    should_handoff: bool
    handoff_reason: str | None = None
    handoff_summary: dict[str, str] | None = None
