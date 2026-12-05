# Architecture

## Request flow

```text
Browser or API client
        |
        v
FastAPI /chat endpoint
        |
        v
Input guardrails
  | allowed                 | blocked
  v                         v
Retriever              Refusal or handoff
  |
  v
Approved help article chunks
  |
  v
Response generator
  |
  v
Output guardrails
  | safe                    | unsafe or unsupported
  v                         v
Cited answer            Human handoff summary
```

## Main components

- `app/knowledge.py` parses Markdown articles and preserves metadata.
- `app/retrieval.py` provides the offline retriever and optional ChromaDB adapter.
- `app/guardrails.py` classifies unsafe, injected, off-topic, and handoff-required requests.
- `app/generation.py` uses OpenAI when configured and a deterministic source-backed fallback otherwise.
- `app/output_guardrails.py` checks generated answers before returning them.
- `app/memory.py` stores bounded conversation history.
- `app/handoff.py` creates a concise support-agent summary.
- `app/observability.py` provides structured logs, request IDs, and in-memory metrics.
- `app/privacy.py` masks common sensitive values before storage.

## Design decisions

1. Retrieval happens before generation so the model receives approved context.
2. Low-confidence results are handed to a human instead of being guessed.
3. Sensitive user content is not written to conversation memory or handoff summaries.
4. The offline path keeps development and tests deterministic without requiring an API key.
5. CI validates the project on Python 3.11 and 3.12.

## Known limitations

- Conversation memory is in-process and is lost when the service restarts.
- The default offline retriever uses keyword scoring rather than true semantic embeddings.
- ChromaDB installation may require a compatible Python environment and native build tools.
- The browser interface is a demonstration UI, not a production authentication layer.
